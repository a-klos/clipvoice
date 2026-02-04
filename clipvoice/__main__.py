"""Main entry point for ClipVoice application."""

import sys
import logging
import signal
import time
from pathlib import Path
from typing import Optional, NoReturn
from enum import Enum

from clipvoice import __version__
from clipvoice.config import Settings
from clipvoice.audio import AudioRecorder
from clipvoice.clipboard import ClipboardManager
from clipvoice.hotkey import HotkeyListener
from clipvoice.ui import NotificationManager
from clipvoice.stt.model import create_engine, STTEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class AppState(Enum):
    """Application states."""

    IDLE = "idle"
    RECORDING = "recording"
    PROCESSING = "processing"
    COPYING = "copying"
    ERROR = "error"


class ClipVoiceApp:
    """Main ClipVoice application controller.

    Coordinates all components and manages the voice-to-clipboard workflow.
    """

    def __init__(self, config_path: Optional[Path] = None) -> None:
        """Initialize the application.

        Args:
            config_path: Optional path to config file
        """
        self.config = Settings(config_path)
        self.state = AppState.IDLE

        # Components
        self.recorder: Optional[AudioRecorder] = None
        self.stt_engine: Optional[STTEngine] = None
        self.clipboard: Optional[ClipboardManager] = None
        self.hotkey_listener: Optional[HotkeyListener] = None
        self.notifications: Optional[NotificationManager] = None

        # Runtime state
        self.running = False
        self._recording_active = False

    def initialize_components(self) -> None:
        """Initialize all components."""
        logger.info("Initializing components...")

        try:
            # Initialize audio recorder
            self.recorder = AudioRecorder(
                sample_rate=self.config.sample_rate,
                silence_threshold=self.config.silence_threshold,
                silence_duration=self.config.silence_duration,
                min_recording_duration=self.config.min_recording_duration,
            )
            logger.info("✓ Audio recorder initialized")

            # Initialize clipboard manager
            self.clipboard = ClipboardManager(
                trim_whitespace=self.config.trim_whitespace,
                auto_capitalize=self.config.auto_capitalize,
                add_period=self.config.add_period,
            )
            logger.info("✓ Clipboard manager initialized")

            # Initialize notification manager
            self.notifications = NotificationManager(
                enable_notifications=self.config.enable_notifications
            )
            logger.info("✓ Notification manager initialized")

            # Initialize STT engine
            if self.config.preload_model:
                logger.info(f"Loading STT model: {self.config.model_name}...")
                self.stt_engine = create_engine(
                    engine_type=self.config.model_engine,
                    model_name=self.config.model_name,
                    device="cuda" if self.config.use_gpu else "cpu",
                    language=self.config.language,
                )
                self.stt_engine.ensure_loaded()
                logger.info("✓ STT engine loaded")
            else:
                logger.info("✓ STT engine will be loaded on first use")

            # Initialize hotkey listener
            self.hotkey_listener = HotkeyListener(
                hotkey_combination=self.config.hotkey,
                on_press_callback=self._on_hotkey_press,
                on_release_callback=self._on_hotkey_release,
            )
            logger.info(f"✓ Hotkey listener initialized: {self.config.hotkey}")

            logger.info("All components initialized successfully!")

        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            raise

    def _on_hotkey_press(self) -> None:
        """Callback when hotkey is pressed - start recording."""
        if self.state != AppState.IDLE or not self.recorder:
            logger.warning(f"Cannot start recording in state: {self.state}")
            return

        try:
            self.state = AppState.RECORDING
            self._recording_active = True

            logger.info("Starting recording...")
            self.recorder.start_recording(auto_stop_on_silence=True)

            if self.notifications:
                self.notifications.notify_recording_started()

        except Exception as e:
            logger.error(f"Error starting recording: {e}")
            self.state = AppState.ERROR
            if self.notifications:
                self.notifications.notify_error(f"Recording error: {e}")

    def _on_hotkey_release(self) -> None:
        """Callback when hotkey is released - stop recording and process."""
        if not self._recording_active or not self.recorder:
            return

        try:
            logger.info("Stopping recording...")
            audio_data = self.recorder.stop_recording()
            self._recording_active = False

            if self.notifications:
                self.notifications.notify_recording_stopped()

            if audio_data is None or len(audio_data) == 0:
                logger.warning("No audio recorded")
                self.state = AppState.IDLE
                if self.notifications:
                    self.notifications.notify_error("No audio recorded")
                return

            # Process the audio
            self._process_audio(audio_data)

        except Exception as e:
            logger.error(f"Error stopping recording: {e}")
            self.state = AppState.ERROR
            if self.notifications:
                self.notifications.notify_error(f"Processing error: {e}")

    def _process_audio(self, audio_data) -> None:  # type: ignore
        """Process recorded audio through STT and copy to clipboard.

        Args:
            audio_data: Recorded audio data
        """
        try:
            self.state = AppState.PROCESSING

            # Get or create STT engine
            if not self.stt_engine:
                logger.info("Loading STT engine...")
                self.stt_engine = create_engine(
                    engine_type=self.config.model_engine,
                    model_name=self.config.model_name,
                    device="cuda" if self.config.use_gpu else "cpu",
                    language=self.config.language,
                )

            # Transcribe audio
            logger.info("Transcribing audio...")
            text, duration = self.stt_engine.transcribe_with_timing(
                audio_data, self.config.sample_rate
            )
            logger.info(f"Transcription completed in {duration:.2f}s: {text}")

            if not text or not text.strip():
                logger.warning("Transcription returned empty text")
                self.state = AppState.IDLE
                if self.notifications:
                    self.notifications.notify_error("No speech detected")
                return

            # Copy to clipboard
            self.state = AppState.COPYING
            if self.clipboard:
                success = self.clipboard.copy_to_clipboard(text)
                if success:
                    logger.info("Text copied to clipboard successfully")
                    if self.notifications:
                        self.notifications.notify_transcription_complete(text)
                else:
                    logger.error("Failed to copy to clipboard")
                    if self.notifications:
                        self.notifications.notify_error("Clipboard copy failed")

            self.state = AppState.IDLE

        except Exception as e:
            logger.error(f"Error processing audio: {e}")
            self.state = AppState.ERROR
            if self.notifications:
                self.notifications.notify_error(f"Transcription error: {e}")

    def start(self) -> None:
        """Start the application."""
        logger.info(f"Starting ClipVoice v{__version__}...")

        # Validate configuration
        try:
            self.config.validate()
            logger.info("Configuration validated")
        except Exception as e:
            logger.error(f"Invalid configuration: {e}")
            sys.exit(1)

        # Initialize components
        try:
            self.initialize_components()
        except Exception as e:
            logger.error(f"Component initialization failed: {e}")
            sys.exit(1)

        # Start hotkey listener
        if self.hotkey_listener:
            self.hotkey_listener.start()
            logger.info("Hotkey listener started")

        self.running = True
        logger.info("ClipVoice is running! Press hotkey to record.")
        logger.info(f"Hotkey: {self.config.hotkey}")
        logger.info("Press Ctrl+C to exit")

        # Keep the application running
        try:
            while self.running:
                time.sleep(0.1)
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")

        self.stop()

    def stop(self) -> None:
        """Stop the application and cleanup."""
        logger.info("Stopping ClipVoice...")
        self.running = False

        # Stop components
        if self.hotkey_listener:
            self.hotkey_listener.stop()

        if self.recorder and self.recorder.is_recording:
            self.recorder.stop_recording()

        if self.stt_engine and self.stt_engine.is_loaded:
            self.stt_engine.unload_model()

        logger.info("ClipVoice stopped")

    def __enter__(self) -> "ClipVoiceApp":
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:  # type: ignore
        """Context manager exit."""
        self.stop()


def main() -> NoReturn:
    """Main application entry point."""
    # Set up signal handlers
    def signal_handler(sig, frame) -> None:  # type: ignore
        logger.info("Signal received, shutting down...")
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Parse command line arguments
    import argparse

    parser = argparse.ArgumentParser(
        description="ClipVoice - Voice to Clipboard Tool"
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Path to configuration file",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"ClipVoice v{__version__}",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Create and run application
    try:
        app = ClipVoiceApp(config_path=args.config)
        app.start()
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        sys.exit(1)

    sys.exit(0)


if __name__ == "__main__":
    main()
