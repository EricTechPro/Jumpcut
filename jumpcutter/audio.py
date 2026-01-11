"""Audio analysis and processing utilities.

This module provides functions for analyzing audio volume levels,
detecting silence, and time-stretching audio using a phase vocoder.
"""

import numpy as np
from pathlib import Path
from typing import Tuple

from scipy.io import wavfile
from audiotsm import phasevocoder
from audiotsm.io.wav import WavReader, WavWriter

from .config import AUDIO_FADE_ENVELOPE_SIZE


def get_max_volume(samples: np.ndarray) -> float:
    """Get the maximum absolute volume from audio samples.

    Handles both positive and negative sample values by taking
    the maximum of both directions.

    Args:
        samples: NumPy array of audio samples.

    Returns:
        Maximum absolute volume as a float.
    """
    if samples.size == 0:
        return 0.0
    max_positive = float(np.max(samples))
    max_negative = float(-np.min(samples))
    return max(max_positive, max_negative)


def load_audio(path: Path) -> Tuple[int, np.ndarray]:
    """Load an audio file and return sample rate and data.

    Args:
        path: Path to the WAV audio file.

    Returns:
        Tuple of (sample_rate, audio_data) where audio_data is a NumPy array.
    """
    return wavfile.read(str(path))


def save_audio(path: Path, sample_rate: int, data: np.ndarray) -> None:
    """Save audio data to a WAV file.

    Args:
        path: Path for the output WAV file.
        sample_rate: Audio sample rate in Hz.
        data: NumPy array of audio samples.
    """
    wavfile.write(str(path), sample_rate, data)


def time_stretch_audio(
    input_path: Path,
    output_path: Path,
    speed: float
) -> np.ndarray:
    """Apply phase vocoder time-stretching to an audio chunk.

    The phase vocoder algorithm preserves pitch while changing playback speed,
    avoiding the "chipmunk effect" of simple resampling.

    Args:
        input_path: Path to the input WAV file.
        output_path: Path for the output WAV file.
        speed: Playback speed multiplier (e.g., 2.0 = twice as fast).

    Returns:
        NumPy array of the time-stretched audio samples.
    """
    with WavReader(str(input_path)) as reader:
        with WavWriter(str(output_path), reader.channels, reader.samplerate) as writer:
            tsm = phasevocoder(reader.channels, speed=speed)
            tsm.run(reader, writer)

    _, stretched_data = wavfile.read(str(output_path))
    return stretched_data


def apply_fade_envelope(
    audio_data: np.ndarray,
    start_index: int,
    length: int,
    fade_size: int = AUDIO_FADE_ENVELOPE_SIZE
) -> None:
    """Apply fade in/out envelope to an audio segment.

    This smooths transitions between speed-changed segments,
    preventing audio clicks and pops at cut points.

    The audio_data array is modified in-place.

    Args:
        audio_data: NumPy array of audio samples (modified in-place).
        start_index: Starting sample index for the fade.
        length: Length of the audio segment in samples.
        fade_size: Number of samples for the fade duration.
    """
    if length <= 0:
        return

    # Handle case where audio is shorter than fade
    effective_fade = min(fade_size, length // 2)
    if effective_fade <= 0:
        return

    end_index = start_index + length

    # Handle stereo vs mono audio
    if len(audio_data.shape) == 2:
        channels = audio_data.shape[1]
    else:
        channels = 1

    # Create fade in mask (0 to 1)
    fade_in = np.arange(effective_fade) / effective_fade
    if channels > 1:
        fade_in = np.repeat(fade_in[:, np.newaxis], channels, axis=1)

    # Create fade out mask (1 to 0)
    fade_out = 1 - fade_in

    # Apply fade in at start of segment
    audio_data[start_index:start_index + effective_fade] = (
        audio_data[start_index:start_index + effective_fade] * fade_in
    )

    # Apply fade out at end of segment
    audio_data[end_index - effective_fade:end_index] = (
        audio_data[end_index - effective_fade:end_index] * fade_out
    )
