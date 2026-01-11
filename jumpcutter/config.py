"""Configuration constants for JumpCutter.

This module contains all configurable parameters and their default values.
Each constant is documented to explain its purpose and effect on processing.
"""

# =============================================================================
# Audio Processing Constants
# =============================================================================

# Audio fade envelope size in samples.
# This controls how many samples are used to fade in/out between speed-changed
# segments, preventing audio clicks and pops at transition points.
# At 44100Hz sample rate, 400 samples = ~9ms fade duration.
AUDIO_FADE_ENVELOPE_SIZE = 400

# Default audio extraction settings
DEFAULT_AUDIO_BITRATE = "160k"  # Audio bitrate for extraction
DEFAULT_AUDIO_CHANNELS = 2      # Stereo audio

# =============================================================================
# Video Processing Constants
# =============================================================================

# Number of digits for frame filename padding.
# With 6 digits, we can handle up to 999,999 frames (~9.25 hours at 30fps).
FRAME_FILENAME_DIGITS = 6

# How often to report progress (every N frames processed).
PROGRESS_INTERVAL = 20

# =============================================================================
# Default Processing Parameters
# =============================================================================

# Audio sample rate in Hz. 44100 is CD quality and widely compatible.
DEFAULT_SAMPLE_RATE = 44100

# Video frame rate in FPS. Used as fallback if auto-detection fails.
DEFAULT_FRAME_RATE = 30.0

# Volume threshold for silence detection (0.0 to 1.0).
# Frames with max volume below this percentage of the video's max volume
# are considered "silent". Lower values = more sensitive to quiet sounds.
# 0.03 (3%) works well for speech with some background noise.
DEFAULT_SILENT_THRESHOLD = 0.03

# Playback speed for non-silent (speech) portions.
# 1.0 = normal speed. Values > 1.0 speed up speech.
DEFAULT_SOUNDED_SPEED = 1.0

# Playback speed for silent portions.
# 5.0 = 5x faster. Use 999999 for instant cuts (removes silence entirely).
DEFAULT_SILENT_SPEED = 5.0

# Number of "silent" frames to include on each side of detected speech.
# This provides context/breathing room around speech segments.
# Higher values = more padding, lower values = tighter cuts.
DEFAULT_FRAME_MARGIN = 1

# JPEG quality for extracted frames (1-31 scale, 1 = best quality).
# Lower numbers = higher quality but larger temp files.
# 3 is a good balance between quality and disk usage.
DEFAULT_FRAME_QUALITY = 3
