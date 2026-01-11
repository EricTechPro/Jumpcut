"""FFmpeg wrapper for safe subprocess execution.

This module provides a safe interface to FFmpeg commands, avoiding shell
injection vulnerabilities and providing proper error handling.
"""

import shutil
import subprocess
from pathlib import Path
from typing import Optional

from .exceptions import FFmpegNotFoundError, ProcessingError


def validate_ffmpeg() -> None:
    """Check that FFmpeg and FFprobe are installed and accessible.

    Raises:
        FFmpegNotFoundError: If FFmpeg or FFprobe is not found in PATH.
    """
    if not shutil.which("ffmpeg"):
        raise FFmpegNotFoundError(
            "FFmpeg not found. Please install it:\n"
            "  macOS:  brew install ffmpeg\n"
            "  Ubuntu: sudo apt install ffmpeg\n"
            "  Windows: Download from https://ffmpeg.org/download.html"
        )
    if not shutil.which("ffprobe"):
        raise FFmpegNotFoundError(
            "FFprobe not found. It should be included with FFmpeg.\n"
            "Please reinstall FFmpeg to get both tools."
        )


def get_video_fps(input_path: Path) -> float:
    """Extract the frame rate (FPS) from a video file using FFprobe.

    Uses FFprobe instead of parsing FFmpeg output, which is more reliable.

    Args:
        input_path: Path to the input video file.

    Returns:
        Frame rate as a float (e.g., 29.97, 30.0, 60.0).

    Raises:
        ProcessingError: If FPS cannot be determined from the video.
    """
    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=r_frame_rate",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(input_path)
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
    except subprocess.CalledProcessError as e:
        raise ProcessingError(
            f"Failed to detect frame rate from video: {e.stderr}"
        )

    fps_str = result.stdout.strip()
    if not fps_str:
        raise ProcessingError(
            "Could not detect frame rate. The file may not contain video."
        )

    try:
        # FFprobe returns FPS as a fraction like "30/1" or "30000/1001"
        if "/" in fps_str:
            num, den = map(int, fps_str.split("/"))
            return num / den if den != 0 else 30.0
        return float(fps_str)
    except ValueError:
        raise ProcessingError(
            f"Could not parse frame rate value: {fps_str}"
        )


def extract_frames(
    input_path: Path,
    output_dir: Path,
    quality: int = 3
) -> None:
    """Extract video frames as JPEG files.

    Args:
        input_path: Path to the input video file.
        output_dir: Directory to save extracted frames.
        quality: JPEG quality (1-31, 1 is best). Default is 3.

    Raises:
        ProcessingError: If frame extraction fails.
    """
    output_pattern = output_dir / "frame%06d.jpg"

    cmd = [
        "ffmpeg",
        "-i", str(input_path),
        "-qscale:v", str(quality),
        str(output_pattern),
        "-hide_banner",
        "-loglevel", "warning",
        "-y"  # Overwrite existing files
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise ProcessingError(
            f"Failed to extract frames: {e.stderr}"
        )


def extract_audio(
    input_path: Path,
    output_path: Path,
    sample_rate: int = 44100
) -> None:
    """Extract audio track from video as a WAV file.

    Args:
        input_path: Path to the input video file.
        output_path: Path for the output WAV file.
        sample_rate: Audio sample rate in Hz. Default is 44100.

    Raises:
        ProcessingError: If audio extraction fails.
    """
    cmd = [
        "ffmpeg",
        "-i", str(input_path),
        "-ab", "160k",
        "-ac", "2",  # Stereo
        "-ar", str(sample_rate),
        "-vn",  # No video
        str(output_path),
        "-hide_banner",
        "-loglevel", "warning",
        "-y"  # Overwrite existing files
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise ProcessingError(
            f"Failed to extract audio: {e.stderr}"
        )


def combine_video_audio(
    frames_pattern: Path,
    audio_path: Path,
    output_path: Path,
    frame_rate: float
) -> None:
    """Combine image frames and audio into a final video file.

    Args:
        frames_pattern: Path pattern for input frames (e.g., "dir/frame%06d.jpg").
        audio_path: Path to the audio WAV file.
        output_path: Path for the output video file.
        frame_rate: Frame rate for the output video.

    Raises:
        ProcessingError: If video assembly fails.
    """
    cmd = [
        "ffmpeg",
        "-framerate", str(frame_rate),
        "-i", str(frames_pattern),
        "-i", str(audio_path),
        "-c:v", "libx264",  # Use H.264 codec for broad compatibility
        "-pix_fmt", "yuv420p",  # Ensure compatibility with most players
        "-c:a", "aac",  # Use AAC audio codec
        "-strict", "experimental",
        str(output_path),
        "-hide_banner",
        "-loglevel", "warning",
        "-y"  # Overwrite existing files
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise ProcessingError(
            f"Failed to combine video and audio: {e.stderr}"
        )
