# JumpCutter

Automatically remove or speed up silent portions of videos.

JumpCutter analyzes the audio track of your video to detect silence (pauses, gaps, dead air) and either speeds up those portions or removes them entirely. Perfect for:

- Editing screen recordings and tutorials
- Tightening up lecture videos
- Removing "ums", pauses, and dead air from recordings
- Creating jump-cut style edits automatically

## How It Works

1. **Extract** - Splits video into frames and audio
2. **Analyze** - Detects which parts have sound vs silence
3. **Process** - Speeds up silent parts (or removes them)
4. **Assemble** - Combines modified frames and audio into final video

The audio is processed using a **phase vocoder** algorithm, which changes speed without affecting pitch (no chipmunk effect).

## Prerequisites

### FFmpeg (Required)

FFmpeg must be installed on your system:

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html
```

### Python 3.8+

```bash
python3 --version  # Should be 3.8 or higher
```

## Installation

### Option 1: Install from source (recommended)

```bash
# Clone the repository
git clone https://github.com/carykh/jumpcutter.git
cd jumpcutter

# Install in development mode
pip install -e .
```

### Option 2: Install dependencies only

```bash
pip install -r requirements.txt
```

## Usage

### Command Line

```bash
# Basic usage - speeds up silences 5x
jumpcutter -i recording.mp4

# Completely remove silent parts (jump cut style)
jumpcutter -i lecture.mov --silent-speed 999999

# Specify output file
jumpcutter -i input.mp4 -o output.mp4

# Adjust silence detection threshold
jumpcutter -i input.mp4 --silent-threshold 0.05

# Speed up everything (speech 1.5x, silence removed)
jumpcutter -i input.mp4 --sounded-speed 1.5 --silent-speed 999999
```

### Python API

```python
from jumpcutter import VideoProcessor, ProcessingConfig

# Default settings (5x speed for silence)
processor = VideoProcessor()
processor.process("input.mp4")

# Jump cut mode - remove silences entirely
config = ProcessingConfig(silent_speed=999999)
processor = VideoProcessor(config)
processor.process("lecture.mov", "lecture_edited.mov")

# Custom configuration
config = ProcessingConfig(
    silent_threshold=0.05,   # More sensitive silence detection
    sounded_speed=1.2,       # Speed up speech slightly
    silent_speed=999999,     # Remove silences
    frame_margin=2,          # Keep 2 frames of padding around speech
)
processor = VideoProcessor(config)
processor.process("recording.mp4")
```

## CLI Options

| Option | Default | Description |
|--------|---------|-------------|
| `-i, --input` | (required) | Input video file |
| `-o, --output` | `input_ALTERED.ext` | Output video file |
| `--silent-threshold` | `0.03` | Volume threshold for silence (0.0-1.0) |
| `--sounded-speed` | `1.0` | Speed for non-silent parts |
| `--silent-speed` | `5.0` | Speed for silent parts (use 999999 to remove) |
| `--frame-margin` | `1` | Silent frames to keep around speech |
| `--sample-rate` | `44100` | Audio sample rate (Hz) |
| `--frame-rate` | auto | Video frame rate (auto-detected) |
| `--frame-quality` | `3` | JPEG quality 1-31 (1=best) |

## Examples

### Remove all silences (jump cut)

```bash
jumpcutter -i tutorial.mp4 --silent-speed 999999
```

### Gentle compression (less aggressive)

```bash
jumpcutter -i lecture.mov --silent-speed 3 --frame-margin 3
```

### Noisy recording (adjust threshold)

```bash
# Higher threshold = only very quiet parts are "silent"
jumpcutter -i noisy_recording.mp4 --silent-threshold 0.08
```

### Speed up everything

```bash
jumpcutter -i long_video.mp4 --sounded-speed 1.5 --silent-speed 10
```

## Troubleshooting

### "FFmpeg not found"

Make sure FFmpeg is installed and in your PATH:

```bash
ffmpeg -version
```

If not installed, see [Prerequisites](#prerequisites).

### Video looks choppy

Try increasing `--frame-quality` (lower number = better quality):

```bash
jumpcutter -i input.mp4 --frame-quality 1
```

### Too much is being cut

Increase the frame margin and/or lower the threshold:

```bash
jumpcutter -i input.mp4 --frame-margin 3 --silent-threshold 0.02
```

### Not enough is being cut

Raise the threshold:

```bash
jumpcutter -i input.mp4 --silent-threshold 0.05
```

### Processing is slow

This is normal for long videos. The tool needs to:
1. Extract every frame as an image
2. Analyze and process audio
3. Re-encode the video

Consider using a higher `--frame-quality` number (lower quality) for faster processing.

## Supported Formats

JumpCutter supports any video format that FFmpeg can read, including:
- MP4, MOV, AVI, MKV, WebM
- Screen recordings from macOS, Windows, Linux
- Files from phones, cameras, screen capture tools

## License

MIT License - see [LICENSE](LICENSE) for details.

## Credits

Original concept and implementation by [carykh](https://github.com/carykh).
Refactored for improved reliability and reusability.
