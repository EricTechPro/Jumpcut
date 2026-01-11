"""Command-line interface for JumpCutter.

This module provides the argument parsing and main entry point for
running JumpCutter from the command line.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from .config import (
    DEFAULT_FRAME_MARGIN,
    DEFAULT_FRAME_QUALITY,
    DEFAULT_SAMPLE_RATE,
    DEFAULT_SILENT_SPEED,
    DEFAULT_SILENT_THRESHOLD,
    DEFAULT_SOUNDED_SPEED,
)
from .exceptions import JumpCutterError
from .processor import ProcessingConfig, VideoProcessor


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser for the CLI.

    Returns:
        Configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        prog="jumpcutter",
        description=(
            "Automatically remove or speed up silent portions of videos. "
            "Uses audio analysis to detect silence and applies time-stretching "
            "with a phase vocoder algorithm to preserve audio quality."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage - speed up silences 5x (default)
  jumpcutter -i recording.mp4

  # Completely remove silent parts (jump cut style)
  jumpcutter -i lecture.mov --silent-speed 999999

  # Adjust silence detection for noisy recordings
  jumpcutter -i input.mp4 --silent-threshold 0.05

  # Speed up both speech and silence
  jumpcutter -i input.mp4 --sounded-speed 1.5 --silent-speed 8

  # Specify output file
  jumpcutter -i input.mp4 -o output.mp4

  # Add more padding around speech
  jumpcutter -i input.mp4 --frame-margin 3

Tips:
  - Use --silent-speed 999999 to completely remove silences
  - Lower --silent-threshold values (e.g., 0.01) detect quieter sounds as speech
  - Higher --frame-margin values keep more context around speech
  - The output file is created as input_ALTERED.ext if not specified
        """,
    )

    parser.add_argument(
        "-i",
        "--input",
        type=Path,
        required=True,
        metavar="FILE",
        help="Input video file path (required)",
    )

    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        metavar="FILE",
        help="Output video file path (default: input_ALTERED.ext)",
    )

    parser.add_argument(
        "--silent-threshold",
        type=float,
        default=DEFAULT_SILENT_THRESHOLD,
        metavar="FLOAT",
        help=(
            f"Volume threshold for silence detection, 0.0-1.0. "
            f"Lower values = more sensitive. (default: {DEFAULT_SILENT_THRESHOLD})"
        ),
    )

    parser.add_argument(
        "--sounded-speed",
        type=float,
        default=DEFAULT_SOUNDED_SPEED,
        metavar="FLOAT",
        help=(
            f"Playback speed for speech/non-silent parts. "
            f"1.0 = normal speed. (default: {DEFAULT_SOUNDED_SPEED})"
        ),
    )

    parser.add_argument(
        "--silent-speed",
        type=float,
        default=DEFAULT_SILENT_SPEED,
        metavar="FLOAT",
        help=(
            f"Playback speed for silent parts. "
            f"Use 999999 for instant cuts. (default: {DEFAULT_SILENT_SPEED})"
        ),
    )

    parser.add_argument(
        "--frame-margin",
        type=int,
        default=DEFAULT_FRAME_MARGIN,
        metavar="INT",
        help=(
            f"Silent frames to keep around speech for context. "
            f"(default: {DEFAULT_FRAME_MARGIN})"
        ),
    )

    parser.add_argument(
        "--sample-rate",
        type=int,
        default=DEFAULT_SAMPLE_RATE,
        metavar="HZ",
        help=f"Audio sample rate in Hz. (default: {DEFAULT_SAMPLE_RATE})",
    )

    parser.add_argument(
        "--frame-rate",
        type=float,
        default=None,
        metavar="FPS",
        help="Video frame rate. (default: auto-detect from input)",
    )

    parser.add_argument(
        "--frame-quality",
        type=int,
        default=DEFAULT_FRAME_QUALITY,
        choices=range(1, 32),
        metavar="1-31",
        help=(
            f"JPEG quality for temp frames. 1=best, 31=worst. "
            f"(default: {DEFAULT_FRAME_QUALITY})"
        ),
    )

    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version="%(prog)s 1.0.0",
    )

    return parser


def validate_args(args: argparse.Namespace) -> None:
    """Validate command-line arguments.

    Args:
        args: Parsed arguments.

    Raises:
        SystemExit: If validation fails.
    """
    if not args.input.exists():
        print(f"Error: Input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    if args.silent_threshold < 0 or args.silent_threshold > 1:
        print(
            "Error: --silent-threshold must be between 0.0 and 1.0",
            file=sys.stderr,
        )
        sys.exit(1)

    if args.sounded_speed <= 0:
        print("Error: --sounded-speed must be greater than 0", file=sys.stderr)
        sys.exit(1)

    if args.silent_speed <= 0:
        print("Error: --silent-speed must be greater than 0", file=sys.stderr)
        sys.exit(1)

    if args.frame_margin < 0:
        print("Error: --frame-margin must be 0 or greater", file=sys.stderr)
        sys.exit(1)

    if args.sample_rate <= 0:
        print("Error: --sample-rate must be greater than 0", file=sys.stderr)
        sys.exit(1)

    if args.frame_rate is not None and args.frame_rate <= 0:
        print("Error: --frame-rate must be greater than 0", file=sys.stderr)
        sys.exit(1)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Main entry point for the CLI.

    Args:
        argv: Command-line arguments. Uses sys.argv if None.

    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    validate_args(args)

    config = ProcessingConfig(
        silent_threshold=args.silent_threshold,
        sounded_speed=args.sounded_speed,
        silent_speed=args.silent_speed,
        frame_margin=args.frame_margin,
        sample_rate=args.sample_rate,
        frame_rate=args.frame_rate,
        frame_quality=args.frame_quality,
    )

    processor = VideoProcessor(config)

    try:
        processor.process(args.input, args.output)
        return 0
    except JumpCutterError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nOperation cancelled.", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
