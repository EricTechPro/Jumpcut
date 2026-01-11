"""JumpCutter - Automatically remove silent portions from videos.

JumpCutter analyzes audio in video files to detect silent portions and
either speeds them up or removes them entirely. It uses a phase vocoder
algorithm for high-quality audio time-stretching that preserves pitch.

Basic Usage:
    >>> from jumpcutter import VideoProcessor, ProcessingConfig
    >>>
    >>> # Use default settings (speed up silence 5x)
    >>> processor = VideoProcessor()
    >>> processor.process("input.mp4")
    >>>
    >>> # Jump cut mode - completely remove silences
    >>> config = ProcessingConfig(silent_speed=999999)
    >>> processor = VideoProcessor(config)
    >>> processor.process("lecture.mov", "lecture_edited.mov")

Command Line:
    $ jumpcutter -i input.mp4 -o output.mp4
    $ jumpcutter -i recording.mov --silent-speed 999999

Requirements:
    - FFmpeg must be installed and accessible in PATH
    - Python 3.8 or later
"""

__version__ = "1.0.0"
__author__ = "carykh (original), refactored for reusability"

from .exceptions import (
    FFmpegNotFoundError,
    InvalidInputError,
    JumpCutterError,
    ProcessingError,
)
from .processor import ProcessingConfig, VideoProcessor

__all__ = [
    "VideoProcessor",
    "ProcessingConfig",
    "JumpCutterError",
    "FFmpegNotFoundError",
    "InvalidInputError",
    "ProcessingError",
]
