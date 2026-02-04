# ClipVoice - Voice to Clipboard Tool

## Project Overview
Build a cross-platform (Linux & macOS) voice-to-clipboard tool that:
- Captures voice input via hotkey
- Converts speech to text using fast, accurate STT models
- Stores text in clipboard for immediate pasting

## Technical Stack Recommendations

### Speech-to-Text Models (Priority Order)
1. **nvidia/canary-1b** - MAXIMUM ACCURACY - Multilingual, best-in-class transcription & translation
2. **nvidia/parakeet-tdt-1.1b** - Latest, most accurate in Parakeet family
3. **nvidia/parakeet-tdt-0.6b-v3** - Fast, good accuracy (as requested)
4. **distil-whisper/distil-large-v3** - Excellent balance of speed/quality
5. **faster-whisper (large-v3)** - Optimized Whisper with CTranslate2
6. **openai/whisper-large-v3-turbo** - Latest OpenAI model

### Core Libraries
- **STT**: `transformers`, `faster-whisper`, or `torch`
- **Audio Recording**: `sounddevice` + `numpy` (cross-platform, no sudo)
- **Clipboard**: `pyperclip` (cross-platform)
- **Hotkeys**: `pynput` (cross-platform, works without sudo)
- **Config**: `pydantic-settings` or `toml`

---

## Implementation Tasks

### Phase 1: Project Setup & Infrastructure

#### Task 1.1: Initialize Python Project
- [ ] Create `pyproject.toml` with Poetry or setup.py
- [ ] Set up virtual environment
- [ ] Define core dependencies:
  - transformers >= 4.35.0
  - torch >= 2.0.0
  - sounddevice >= 0.4.6
  - numpy >= 1.24.0
  - pyperclip >= 1.8.2
  - pynput >= 1.7.6
- [ ] Add dev dependencies (black, ruff, pytest)
- [ ] Create `.gitignore` for Python projects

#### Task 1.2: Project Structure
```
clipvoice/
├── clipvoice/
│   ├── __init__.py
│   ├── __main__.py          # Entry point
│   ├── audio/
│   │   ├── __init__.py
│   │   ├── recorder.py      # Audio recording logic
│   │   └── processor.py     # Audio preprocessing
│   ├── stt/
│   │   ├── __init__.py
│   │   ├── model.py         # STT model wrapper
│   │   └── engines/         # Different engine implementations
│   │       ├── canary.py
│   │       ├── parakeet.py
│   │       ├── whisper.py
│   │       └── faster_whisper.py
│   ├── clipboard/
│   │   ├── __init__.py
│   │   └── manager.py       # Clipboard operations
│   ├── hotkey/
│   │   ├── __init__.py
│   │   └── listener.py      # Hotkey listener
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py      # Configuration management
│   └── ui/
│       ├── __init__.py
│       └── notifications.py # System notifications
├── tests/
├── config.toml.example
├── pyproject.toml
└── README.md
```

#### Task 1.3: Configuration System
- [ ] Create `config.toml` schema with:
  - Model selection (canary/parakeet/whisper/faster-whisper)
  - Model size/variant
  - Hotkey binding (default: Ctrl+Shift+Space for push-to-talk)
  - Audio settings (sample rate, minimum recording duration)
  - Language preference
  - Clipboard settings
- [ ] Implement config loader in `config/settings.py`
- [ ] Add config validation
- [ ] Support XDG Base Directory on Linux (`~/.config/clipvoice/`)
- [ ] Support `~/Library/Application Support/clipvoice/` on macOS

---

### Phase 2: Audio Recording Module

#### Task 2.1: Audio Recorder Implementation
- [ ] Implement `AudioRecorder` class in `audio/recorder.py`:
  - Use `sounddevice` for cross-platform recording
  - Support configurable sample rate (16kHz default for STT)
  - Real-time audio buffering
  - Voice Activity Detection (VAD) to detect speech end
  - Stop recording on silence (configurable threshold)

#### Task 2.2: Audio Preprocessing
- [ ] Implement `AudioProcessor` in `audio/processor.py`:
  - Convert audio to correct format for STT models
  - Resample if needed (most STT models want 16kHz mono)
  - Normalize audio levels
  - Apply noise reduction (optional, via `noisereduce`)

#### Task 2.3: Recording States & Feedback
- [ ] Push-to-talk mode (hold hotkey to record, release to stop)
- [ ] Auto-stop on silence detection (if hotkey held too long)
- [ ] Visual/audio feedback during recording (system tray icon change or beep)
- [ ] Handle accidental quick taps (minimum recording duration)

---

### Phase 3: Speech-to-Text Engine

#### Task 3.1: Base STT Interface
- [ ] Create abstract `STTEngine` base class in `stt/model.py`:
  - `load_model()` method
  - `transcribe(audio_data)` method
  - `unload_model()` method for cleanup
- [ ] Implement model caching/preloading on startup

#### Task 3.2: Canary Engine Implementation (MAXIMUM ACCURACY)
- [ ] Implement `CanaryEngine` in `stt/engines/canary.py`:
  - Load nvidia/canary-1b (best accuracy for transcription)
  - Supports multilingual transcription and translation
  - Use NeMo or transformers pipeline
  - Support CUDA acceleration (required for best performance)
  - Handle audio preprocessing (16kHz, mono)
  - Optional: Implement punctuation and capitalization
  - Optional: Support translation to English mode

#### Task 3.3: Parakeet Engine Implementation
- [ ] Implement `ParakeetEngine` in `stt/engines/parakeet.py`:
  - Load nvidia/parakeet-tdt-0.6b-v3 or 1.1b
  - Use transformers pipeline or AutoModel
  - Optimize with torch.compile() for faster inference
  - Support CUDA/Metal acceleration detection
  - Handle audio format conversion

#### Task 3.4: Whisper Engine Implementation
- [ ] Implement `WhisperEngine` in `stt/engines/whisper.py`:
  - Load distil-whisper/distil-large-v3
  - Use transformers pipeline with optimizations
  - Support batched inference for longer audio
  - Implement language detection (optional)

#### Task 3.5: Faster-Whisper Engine (Optional)
- [ ] Implement `FasterWhisperEngine` in `stt/engines/faster_whisper.py`:
  - Use CTranslate2-optimized models
  - Much faster inference than standard Whisper
  - Lower memory footprint

#### Task 3.6: Model Selection & Benchmarking
- [ ] Create model comparison script
- [ ] Benchmark speed and accuracy on sample audio
- [ ] Document recommended models for different hardware:
  - CPU-only: distil-whisper/distil-medium.en or parakeet-0.6b
  - GPU (NVIDIA): nvidia/canary-1b (max accuracy), parakeet-tdt-1.1b, or faster-whisper large-v3
  - Apple Silicon: Use MLX-optimized whisper

---

### Phase 4: Clipboard Integration

#### Task 4.1: Clipboard Manager
- [ ] Implement `ClipboardManager` in `clipboard/manager.py`:
  - Use `pyperclip` for cross-platform support
  - Method to copy text to clipboard
  - Method to verify clipboard content
  - Handle clipboard access errors gracefully

#### Task 4.2: Post-Processing
- [ ] Text cleaning options:
  - Remove/keep punctuation
  - Trim whitespace
  - Capitalization options
  - Custom text replacements (config-based)
- [ ] Append vs replace clipboard mode

---

### Phase 5: Hotkey System

#### Task 5.1: Global Hotkey Listener
- [ ] Implement `HotkeyListener` in `hotkey/listener.py`:
  - Use `pynput` for cross-platform support
  - Register configurable hotkey combination
  - Handle modifier keys (Ctrl, Shift, Alt, Meta/Cmd)
  - Support multiple hotkeys for different actions

#### Task 5.2: Hotkey Actions
- [ ] Push-to-talk recording (press and hold)
- [ ] Release hotkey to stop recording and transcribe
- [ ] Cancel recording with Esc (if needed during hold)
- [ ] Quick paste after transcription (optional)
- [ ] Open settings hotkey (optional)

#### Task 5.3: Platform-Specific Considerations
- [ ] Linux: Test on X11 and Wayland
  - Wayland may have limitations, document workarounds
- [ ] macOS: Request accessibility permissions
  - Show dialog if permissions not granted
- [ ] Handle hotkey conflicts with system shortcuts

---

### Phase 6: User Interface & Feedback

#### Task 6.1: System Tray Icon (Optional)
- [ ] Add system tray icon using `pystray` or `rumps` (macOS)
- [ ] Show recording status in tray
- [ ] Right-click menu:
  - Start/Stop recording
  - Settings
  - Quit

#### Task 6.2: Notifications
- [ ] Implement notifications in `ui/notifications.py`:
  - Use `plyer` or platform-specific libraries
  - Notify when recording starts
  - Notify when transcription completes
  - Show transcribed text preview
  - Error notifications

#### Task 6.3: Visual Feedback
- [ ] Show floating indicator during recording
- [ ] Progress indicator during transcription
- [ ] Success/error indicators

---

### Phase 7: Main Application Logic

#### Task 7.1: Application Controller
- [ ] Implement main controller in `__main__.py`:
  - Initialize all components (recorder, STT, clipboard, hotkey)
  - Coordinate workflow:
    1. Hotkey pressed → Start recording
    2. Hotkey held → Continue recording
    3. Hotkey released → Stop recording
    4. Audio sent to STT → Transcribe
    5. Text → Copy to clipboard
    6. Notify user
  - Handle errors gracefully at each step

#### Task 7.2: State Management
- [ ] Define application states:
  - IDLE
  - RECORDING
  - PROCESSING
  - COPYING
  - ERROR
- [ ] Prevent overlapping recordings
- [ ] Queue requests if busy (optional)

#### Task 7.3: Resource Management
- [ ] Lazy load STT model on first use (faster startup)
- [ ] Or preload model on startup for minimal latency
- [ ] Cleanup audio buffers after use
- [ ] Handle graceful shutdown (Ctrl+C, SIGTERM)

---

### Phase 8: Testing & Optimization

#### Task 8.1: Unit Tests
- [ ] Test audio recording and preprocessing
- [ ] Test STT engine with sample audio files
- [ ] Test clipboard operations
- [ ] Test config loading and validation

#### Task 8.2: Integration Tests
- [ ] End-to-end workflow test
- [ ] Test hotkey registration and triggering
- [ ] Test error recovery

#### Task 8.3: Performance Optimization
- [ ] Profile transcription latency
- [ ] Optimize model loading time
- [ ] Reduce memory footprint
- [ ] Test on CPU vs GPU

#### Task 8.4: Platform Testing
- [ ] Test on Ubuntu/Debian (X11)
- [ ] Test on Ubuntu/Fedora (Wayland)
- [ ] Test on macOS Sonoma/Sequoia
- [ ] Document platform-specific quirks

---

### Phase 9: Documentation & Distribution

#### Task 9.1: User Documentation
- [ ] Update README.md with:
  - Installation instructions
  - Quick start guide
  - Configuration options
  - Troubleshooting
  - Model comparison table
- [ ] Create CONFIGURATION.md with all settings explained
- [ ] Add usage examples and GIFs/screenshots

#### Task 9.2: Developer Documentation
- [ ] Add docstrings to all public APIs
- [ ] Create CONTRIBUTING.md
- [ ] Document architecture and design decisions
- [ ] Add type hints throughout

#### Task 9.3: Packaging
- [ ] Create standalone executable with PyInstaller/Nuitka
- [ ] Linux: Create .deb, .rpm, or AppImage
- [ ] macOS: Create .app bundle or .dmg
- [ ] Add to PyPI for `pip install clipvoice`

#### Task 9.4: CI/CD
- [ ] GitHub Actions workflow for testing
- [ ] Automated releases on tag push
- [ ] Build binaries for each platform

---

## Additional Features (Future Enhancements)

- [ ] Multiple language support with auto-detection
- [ ] Custom vocabulary/word lists for better accuracy
- [ ] Punctuation and formatting commands ("new line", "period")
- [ ] Integration with specific apps (auto-paste mode)
- [ ] Cloud STT fallback (Google/Azure/OpenAI Whisper API)
- [ ] Streaming transcription (real-time display)
- [ ] Text-to-speech playback of transcription
- [ ] Transcription history/log
- [ ] Custom hotkey macros
- [ ] Speaker diarization for multi-speaker audio

---

## Recommended Model Decision Matrix

| Use Case | Hardware | Recommended Model | Notes |
|----------|----------|-------------------|-------|
| **MAX Accuracy** | **NVIDIA GPU** | **nvidia/canary-1b** | **Best-in-class, multilingual, supports translation** |
| Best Accuracy (Fast) | NVIDIA GPU | parakeet-tdt-1.1b | Excellent accuracy, faster than Canary |
| Fastest CPU | Any | parakeet-tdt-0.6b-v3 | 2-3x faster than Whisper |
| Balanced | NVIDIA GPU | distil-whisper/distil-large-v3 | Great quality, fast |
| Apple Silicon | M1/M2/M3 | mlx-community/whisper-large-v3-turbo | Optimized for Metal |
| CPU Only | Any | distil-whisper/distil-medium.en | Good enough, reasonable speed |
| Ultra-fast | NVIDIA GPU | faster-whisper + large-v3 | CTranslate2 optimized |

---

## Quick Start Implementation Priority

1. **MVP (Minimal Viable Product)**:
   - Tasks 1.1-1.3 (Setup)
   - Task 2.1 (Basic recording)
   - Task 3.1-3.2 (Canary engine for max accuracy) OR Task 3.1+3.3 (Parakeet for speed)
   - Task 4.1 (Clipboard)
   - Task 5.1 (Hotkeys)
   - Task 7.1 (Main logic)

2. **Polish**:
   - Task 6.2 (Notifications)
   - Task 2.3 (Recording feedback)
   - Task 3.6 (Model selection)

3. **Production Ready**:
   - Phase 8 (Testing)
   - Phase 9 (Documentation & packaging)
