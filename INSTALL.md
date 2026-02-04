# ClipVoice Installation Guide

## System Requirements

### Linux

Install required system libraries:

```bash
# Debian/Ubuntu
sudo apt-get install portaudio19-dev python3-pyaudio xclip

# For Wayland users, use wl-clipboard instead
sudo apt-get install portaudio19-dev python3-pyaudio wl-clipboard

# Fedora/RHEL
sudo dnf install portaudio-devel xclip

# Arch Linux
sudo pacman -S portaudio xclip
```

**Note**: xclip is required for clipboard operations on X11. Wayland users should install `wl-clipboard` instead.

### macOS

PortAudio is usually available via Homebrew:

```bash
brew install portaudio
```

### Windows

PortAudio DLLs are typically bundled with sounddevice. No additional installation needed.

## Quick Start

### 1. Install Core Dependencies

```bash
poetry install
```

This installs the core dependencies needed for audio recording, clipboard operations, and hotkey handling.

### 2. Install ML Dependencies (STT Models)

Due to the large size of PyTorch and transformer models, ML dependencies are optional and must be installed separately:

```bash
poetry install --with ml
```

**Note**: This will download ~2GB+ of packages including PyTorch with CUDA support.

### 3. CPU-Only PyTorch (Alternative)

If you don't have a CUDA-compatible GPU or want a smaller installation:

```bash
poetry run pip install torch --index-url https://download.pytorch.org/whl/cpu
poetry run pip install transformers
```

### 4. Verify Installation

```bash
poetry run python -c "import sounddevice, pyperclip, pynput; print('Core dependencies OK')"
```

With ML dependencies:

```bash
poetry run python -c "import torch, transformers; print(f'PyTorch: {torch.__version__}, CUDA: {torch.cuda.is_available()}')"
```

## Development Setup

```bash
# Install with dev dependencies (already included by default)
poetry install

# Run tests
poetry run pytest

# Format code
poetry run black clipvoice/

# Lint code
poetry run ruff check clipvoice/
```

## Platform-Specific Notes

### Linux

- **Wayland users**: Some hotkey functionality may be limited. X11 is recommended.
- **Audio permissions**: May need to add user to `audio` group: `sudo usermod -a -G audio $USER`

### macOS

- **Accessibility permissions**: The app will request permission to monitor keyboard input for hotkeys.
- First run: System Preferences → Security & Privacy → Accessibility → Grant permission to Terminal or your Python app.

## Troubleshooting

### Disk Space Issues

If you get "No space left on device" errors during `poetry install --with ml`:

1. Free up disk space (PyTorch requires ~2-3GB)
2. Use CPU-only PyTorch (see above)
3. Install to a different location with more space

### CUDA Not Available

If `torch.cuda.is_available()` returns `False` but you have an NVIDIA GPU:

1. Install NVIDIA drivers
2. Install CUDA toolkit matching your PyTorch version
3. Or use CPU-only version for testing

### Audio Device Errors

If you get audio device errors:

```bash
# List available audio devices
poetry run python -m sounddevice
```

Configure the device in `config.toml` if needed.
