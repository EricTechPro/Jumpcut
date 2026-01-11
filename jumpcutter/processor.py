"""Main video processing logic.

This module contains the VideoProcessor class which orchestrates the
complete video processing pipeline: frame extraction, audio analysis,
silence detection, time-stretching, and final video assembly.
"""

import math
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np

from . import audio, ffmpeg, video
from .config import (
    DEFAULT_FRAME_MARGIN,
    DEFAULT_FRAME_QUALITY,
    DEFAULT_FRAME_RATE,
    DEFAULT_SAMPLE_RATE,
    DEFAULT_SILENT_SPEED,
    DEFAULT_SILENT_THRESHOLD,
    DEFAULT_SOUNDED_SPEED,
)
from .exceptions import InvalidInputError, ProcessingError


@dataclass
class ProcessingConfig:
    """Configuration settings for video processing.

    Attributes:
        silent_threshold: Volume threshold (0.0-1.0) for silence detection.
            Frames below this percentage of max volume are considered silent.
        sounded_speed: Playback speed for non-silent portions (1.0 = normal).
        silent_speed: Playback speed for silent portions (999999 = instant cut).
        frame_margin: Number of silent frames to keep around speech for context.
        sample_rate: Audio sample rate in Hz for processing.
        frame_rate: Video frame rate. None = auto-detect from input.
        frame_quality: JPEG quality for frames (1-31, 1 = best).
    """

    silent_threshold: float = DEFAULT_SILENT_THRESHOLD
    sounded_speed: float = DEFAULT_SOUNDED_SPEED
    silent_speed: float = DEFAULT_SILENT_SPEED
    frame_margin: int = DEFAULT_FRAME_MARGIN
    sample_rate: int = DEFAULT_SAMPLE_RATE
    frame_rate: Optional[float] = None  # Auto-detect if None
    frame_quality: int = DEFAULT_FRAME_QUALITY


class VideoProcessor:
    """Process videos to remove or speed up silent portions.

    This class implements a multi-stage pipeline:
    1. Extract frames and audio from input video
    2. Analyze audio to detect silent vs. non-silent segments
    3. Apply time-stretching to audio based on speed settings
    4. Map video frames to match the new audio timing
    5. Assemble the final video from modified frames and audio

    Example:
        >>> config = ProcessingConfig(silent_speed=999999)  # Jump cut mode
        >>> processor = VideoProcessor(config)
        >>> output = processor.process("input.mp4")
        >>> print(f"Saved to: {output}")
    """

    def __init__(self, config: Optional[ProcessingConfig] = None):
        """Initialize the processor with configuration settings.

        Args:
            config: Processing configuration. Uses defaults if None.
        """
        self.config = config or ProcessingConfig()
        self._temp_dir: Optional[Path] = None

    def process(
        self,
        input_path: Path,
        output_path: Optional[Path] = None
    ) -> Path:
        """Process a video file to remove/speed up silent portions.

        Args:
            input_path: Path to the input video file.
            output_path: Path for the output file. Auto-generated if None.

        Returns:
            Path to the processed output video file.

        Raises:
            InvalidInputError: If input file doesn't exist.
            FFmpegNotFoundError: If FFmpeg is not installed.
            ProcessingError: If an error occurs during processing.
        """
        input_path = Path(input_path).resolve()

        if not input_path.exists():
            raise InvalidInputError(f"Input file not found: {input_path}")

        if not input_path.is_file():
            raise InvalidInputError(f"Input path is not a file: {input_path}")

        if output_path is None:
            output_path = self._generate_output_path(input_path)
        else:
            output_path = Path(output_path).resolve()

        # Validate FFmpeg is available
        ffmpeg.validate_ffmpeg()

        # Create temp directory for intermediate files
        self._temp_dir = Path(tempfile.mkdtemp(prefix="jumpcutter_"))

        try:
            return self._process_video(input_path, output_path)
        finally:
            self._cleanup()

    def _process_video(self, input_path: Path, output_path: Path) -> Path:
        """Internal video processing pipeline.

        Args:
            input_path: Validated input path.
            output_path: Output path for the processed video.

        Returns:
            Path to the output video.
        """
        # Step 1: Detect frame rate from input video
        frame_rate = self.config.frame_rate
        if frame_rate is None:
            try:
                frame_rate = ffmpeg.get_video_fps(input_path)
                print(f"Detected frame rate: {frame_rate:.2f} fps")
            except ProcessingError:
                frame_rate = DEFAULT_FRAME_RATE
                print(f"Could not detect frame rate, using default: {frame_rate} fps")

        # Step 2: Extract frames
        print("Extracting frames...")
        ffmpeg.extract_frames(
            input_path,
            self._temp_dir,
            self.config.frame_quality
        )

        # Step 3: Extract audio
        print("Extracting audio...")
        audio_path = self._temp_dir / "audio.wav"
        ffmpeg.extract_audio(
            input_path,
            audio_path,
            self.config.sample_rate
        )

        # Step 4: Load and analyze audio
        print("Analyzing audio for silence detection...")
        sample_rate, audio_data = audio.load_audio(audio_path)

        # Handle mono audio by converting to stereo-like shape
        if len(audio_data.shape) == 1:
            audio_data = audio_data.reshape(-1, 1)

        chunks = self._detect_chunks(audio_data, sample_rate, frame_rate)
        print(f"Found {len(chunks)} audio segments")

        # Step 5: Process chunks with speed changes
        print("Processing audio and video segments...")
        output_audio = self._process_chunks(
            chunks, audio_data, sample_rate, frame_rate
        )

        # Step 6: Save processed audio
        new_audio_path = self._temp_dir / "audioNew.wav"
        audio.save_audio(new_audio_path, self.config.sample_rate, output_audio)

        # Step 7: Combine frames and audio into final video
        print("Assembling final video...")
        ffmpeg.combine_video_audio(
            self._temp_dir / "newFrame%06d.jpg",
            new_audio_path,
            output_path,
            frame_rate
        )

        print(f"Done! Output saved to: {output_path}")
        return output_path

    def _detect_chunks(
        self,
        audio_data: np.ndarray,
        sample_rate: int,
        frame_rate: float
    ) -> List[Tuple[int, int, bool]]:
        """Detect chunks of loud and silent audio.

        Analyzes the audio to find segments that are above or below
        the silence threshold, grouping consecutive frames of the
        same type together.

        Args:
            audio_data: NumPy array of audio samples.
            sample_rate: Audio sample rate in Hz.
            frame_rate: Video frame rate in FPS.

        Returns:
            List of tuples (start_frame, end_frame, is_loud) where
            is_loud is True for non-silent segments.
        """
        max_volume = audio.get_max_volume(audio_data)
        if max_volume == 0:
            # Completely silent audio - return single silent chunk
            return [(0, 1, False)]

        samples_per_frame = sample_rate / frame_rate
        frame_count = int(math.ceil(audio_data.shape[0] / samples_per_frame))

        if frame_count == 0:
            return [(0, 1, False)]

        # Step 1: Detect which frames have loud audio
        has_loud = np.zeros(frame_count)
        for i in range(frame_count):
            start = int(i * samples_per_frame)
            end = min(int((i + 1) * samples_per_frame), audio_data.shape[0])
            chunk_max = audio.get_max_volume(audio_data[start:end])
            chunk_volume = chunk_max / max_volume
            if chunk_volume >= self.config.silent_threshold:
                has_loud[i] = 1

        # Step 2: Apply frame margin around loud frames
        should_include = np.zeros(frame_count)
        margin = self.config.frame_margin
        for i in range(frame_count):
            start = max(0, i - margin)
            end = min(frame_count, i + 1 + margin)
            should_include[i] = np.max(has_loud[start:end])

        # Step 3: Build chunks by grouping consecutive frames
        chunks = []
        chunk_start = 0

        for i in range(1, frame_count):
            if should_include[i] != should_include[i - 1]:
                is_loud = bool(should_include[i - 1])
                chunks.append((chunk_start, i, is_loud))
                chunk_start = i

        # Add final chunk
        if frame_count > 0:
            is_loud = bool(should_include[frame_count - 1])
            chunks.append((chunk_start, frame_count, is_loud))

        return chunks

    def _process_chunks(
        self,
        chunks: List[Tuple[int, int, bool]],
        audio_data: np.ndarray,
        sample_rate: int,
        frame_rate: float
    ) -> np.ndarray:
        """Process each chunk with the appropriate speed setting.

        Time-stretches audio for each chunk based on whether it's
        loud or silent, and maps video frames accordingly.

        Args:
            chunks: List of (start_frame, end_frame, is_loud) tuples.
            audio_data: NumPy array of audio samples.
            sample_rate: Audio sample rate in Hz.
            frame_rate: Video frame rate in FPS.

        Returns:
            NumPy array of processed audio samples.
        """
        max_volume = audio.get_max_volume(audio_data)
        if max_volume == 0:
            max_volume = 1  # Prevent division by zero

        samples_per_frame = sample_rate / frame_rate

        # Initialize output audio array
        audio_channels = audio_data.shape[1] if len(audio_data.shape) > 1 else 1
        output_audio = np.zeros((0, audio_channels), dtype=np.float64)

        output_pointer = 0  # Current position in output audio
        last_existing_frame = 0  # Track last valid frame for fallback

        for chunk_start, chunk_end, is_loud in chunks:
            # Select speed based on whether this chunk is loud or silent
            speed = self.config.sounded_speed if is_loud else self.config.silent_speed

            # Extract audio samples for this chunk
            start_sample = int(chunk_start * samples_per_frame)
            end_sample = int(chunk_end * samples_per_frame)
            end_sample = min(end_sample, audio_data.shape[0])

            if start_sample >= end_sample:
                continue

            audio_chunk = audio_data[start_sample:end_sample].copy()

            # Time-stretch the audio chunk
            temp_start = self._temp_dir / "tempStart.wav"
            temp_end = self._temp_dir / "tempEnd.wav"
            audio.save_audio(temp_start, self.config.sample_rate, audio_chunk)

            try:
                altered_audio = audio.time_stretch_audio(temp_start, temp_end, speed)
            except Exception as e:
                print(f"Warning: Audio stretch failed for chunk, skipping: {e}")
                continue

            # Ensure altered audio has correct shape
            if len(altered_audio.shape) == 1:
                altered_audio = altered_audio.reshape(-1, 1)

            # Normalize and append to output
            chunk_length = altered_audio.shape[0]
            if chunk_length == 0:
                continue

            end_pointer = output_pointer + chunk_length

            # Normalize audio relative to max volume
            normalized_audio = altered_audio.astype(np.float64) / max_volume

            # Resize output array to accommodate new audio
            output_audio = np.concatenate((output_audio, normalized_audio))

            # Apply fade envelope to smooth transitions
            audio.apply_fade_envelope(output_audio, output_pointer, chunk_length)

            # Map video frames for this chunk
            start_output_frame = int(math.ceil(output_pointer / samples_per_frame))
            end_output_frame = int(math.ceil(end_pointer / samples_per_frame))

            for out_frame in range(start_output_frame, end_output_frame):
                # Calculate which input frame corresponds to this output frame
                progress_in_chunk = (out_frame - start_output_frame)
                in_frame = int(chunk_start + speed * progress_in_chunk)

                # Clamp to valid range
                in_frame = max(0, min(in_frame, chunk_end - 1))

                if video.copy_frame(self._temp_dir, in_frame, out_frame):
                    last_existing_frame = in_frame
                else:
                    # Frame doesn't exist, use last valid frame
                    video.copy_frame(self._temp_dir, last_existing_frame, out_frame)

            output_pointer = end_pointer

        return output_audio

    def _generate_output_path(self, input_path: Path) -> Path:
        """Generate output filename from input path.

        Appends "_ALTERED" to the filename while preserving extension.

        Args:
            input_path: Original input file path.

        Returns:
            Generated output path.
        """
        stem = input_path.stem
        suffix = input_path.suffix
        return input_path.parent / f"{stem}_ALTERED{suffix}"

    def _cleanup(self) -> None:
        """Clean up temporary files and directories."""
        if self._temp_dir and self._temp_dir.exists():
            try:
                shutil.rmtree(self._temp_dir)
            except Exception as e:
                print(f"Warning: Could not clean up temp directory: {e}")
