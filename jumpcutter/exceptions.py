"""Custom exceptions for JumpCutter.

This module defines exception classes for handling various error conditions
that can occur during video processing.
"""


class JumpCutterError(Exception):
    """Base exception for all JumpCutter errors.

    All custom exceptions in this package inherit from this class,
    making it easy to catch any JumpCutter-specific error.
    """
    pass


class FFmpegNotFoundError(JumpCutterError):
    """Raised when FFmpeg or FFprobe is not installed or not in PATH.

    FFmpeg is required for video/audio extraction and final video assembly.
    Install with: brew install ffmpeg (macOS) or apt install ffmpeg (Linux)
    """
    pass


class InvalidInputError(JumpCutterError):
    """Raised when the input file is invalid, missing, or unsupported.

    This can occur when:
    - The file path doesn't exist
    - The file is not a valid video format
    - The file has no audio track (required for silence detection)
    """
    pass


class ProcessingError(JumpCutterError):
    """Raised when an error occurs during video/audio processing.

    This can occur during:
    - Frame extraction
    - Audio extraction or analysis
    - Time-stretching operations
    - Final video assembly
    """
    pass
