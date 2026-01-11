"""Video frame manipulation utilities.

This module provides functions for working with extracted video frames,
including copying, renaming, and managing frame files.
"""

import shutil
from pathlib import Path

from .config import FRAME_FILENAME_DIGITS, PROGRESS_INTERVAL


def get_frame_path(
    temp_dir: Path,
    frame_number: int,
    prefix: str = "frame"
) -> Path:
    """Get the file path for a specific frame.

    Frame numbering starts at 1 (not 0) to match FFmpeg's output.

    Args:
        temp_dir: Directory containing frame files.
        frame_number: Zero-based frame index.
        prefix: Filename prefix ("frame" for input, "newFrame" for output).

    Returns:
        Path object for the frame file.
    """
    # FFmpeg uses 1-based numbering, so add 1 to our 0-based index
    filename = f"{prefix}{frame_number + 1:0{FRAME_FILENAME_DIGITS}d}.jpg"
    return temp_dir / filename


def copy_frame(
    temp_dir: Path,
    input_frame: int,
    output_frame: int,
    verbose: bool = True
) -> bool:
    """Copy a source frame to a new output frame position.

    This is used to map original frames to their new positions in the
    time-altered video. Frames may be duplicated or skipped depending
    on the speed settings.

    Args:
        temp_dir: Directory containing frame files.
        input_frame: Zero-based index of the source frame.
        output_frame: Zero-based index for the output frame.
        verbose: If True, print progress every PROGRESS_INTERVAL frames.

    Returns:
        True if the frame was copied successfully, False if source doesn't exist.
    """
    src = get_frame_path(temp_dir, input_frame, "frame")
    dst = get_frame_path(temp_dir, output_frame, "newFrame")

    if not src.exists():
        return False

    shutil.copy2(src, dst)

    if verbose and (output_frame + 1) % PROGRESS_INTERVAL == 0:
        print(f"{output_frame + 1} time-altered frames saved.")

    return True


def count_frames(temp_dir: Path, prefix: str = "frame") -> int:
    """Count the number of extracted frames in a directory.

    Args:
        temp_dir: Directory containing frame files.
        prefix: Filename prefix to count.

    Returns:
        Number of frame files found.
    """
    pattern = f"{prefix}*.jpg"
    return len(list(temp_dir.glob(pattern)))
