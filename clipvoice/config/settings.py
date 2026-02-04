"""Application settings and configuration management."""

import sys
from typing import Optional, Any
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # type: ignore

import tomli_w


class Settings:
    """Application configuration settings.

    Loads configuration from:
    - Linux: ~/.config/clipvoice/config.toml
    - macOS: ~/Library/Application Support/clipvoice/config.toml
    """

    def __init__(self, config_path: Optional[Path] = None) -> None:
        """Initialize settings.

        Args:
            config_path: Optional custom config file path
        """
        self.config_path = config_path or self._get_default_config_path()

        # Model settings
        self.model_engine: str = "canary"
        self.model_name: str = "nvidia/canary-1b"

        # Audio settings
        self.sample_rate: int = 16000
        self.min_recording_duration: float = 0.5
        self.silence_threshold: float = 0.01
        self.silence_duration: float = 1.0

        # Hotkey settings
        self.hotkey: str = "<ctrl>+<shift>+<space>"

        # Language settings
        self.language: str = "en"

        # Clipboard settings
        self.auto_paste: bool = False
        self.trim_whitespace: bool = True
        self.auto_capitalize: bool = True
        self.add_period: bool = False

        # UI settings
        self.enable_notifications: bool = True
        self.show_preview: bool = True
        self.show_recording_indicator: bool = True

        # Performance settings
        self.preload_model: bool = True
        self.use_gpu: bool = True
        self.num_threads: int = 0

        # Auto-detect language
        self.auto_detect_language: bool = False

        # Load config if it exists
        if self.config_path.exists():
            self.load()

    def _get_default_config_path(self) -> Path:
        """Get the default configuration file path based on platform.

        Returns:
            Path to config file
        """
        # TODO: Implement XDG base directory support for Linux
        # TODO: Implement ~/Library/Application Support for macOS
        import platform
        system = platform.system()

        if system == "Linux":
            config_dir = Path.home() / ".config" / "clipvoice"
        elif system == "Darwin":  # macOS
            config_dir = Path.home() / "Library" / "Application Support" / "clipvoice"
        else:  # Windows
            config_dir = Path.home() / "AppData" / "Local" / "clipvoice"

        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir / "config.toml"

    def load(self) -> None:
        """Load configuration from file.

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValueError: If config file is invalid
        """
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        try:
            with open(self.config_path, "rb") as f:
                config_data = tomllib.load(f)

            # Load model settings
            if "model" in config_data:
                self.model_engine = config_data["model"].get("engine", self.model_engine)
                self.model_name = config_data["model"].get("model_name", self.model_name)

            # Load audio settings
            if "audio" in config_data:
                self.sample_rate = config_data["audio"].get("sample_rate", self.sample_rate)
                self.min_recording_duration = config_data["audio"].get(
                    "min_recording_duration", self.min_recording_duration
                )
                self.silence_threshold = config_data["audio"].get(
                    "silence_threshold", self.silence_threshold
                )
                self.silence_duration = config_data["audio"].get(
                    "silence_duration", self.silence_duration
                )

            # Load hotkey settings
            if "hotkey" in config_data:
                self.hotkey = config_data["hotkey"].get("combination", self.hotkey)

            # Load language settings
            if "language" in config_data:
                self.language = config_data["language"].get("code", self.language)
                self.auto_detect_language = config_data["language"].get(
                    "auto_detect", self.auto_detect_language
                )

            # Load clipboard settings
            if "clipboard" in config_data:
                self.auto_paste = config_data["clipboard"].get("auto_paste", self.auto_paste)

                if "processing" in config_data["clipboard"]:
                    proc = config_data["clipboard"]["processing"]
                    self.trim_whitespace = proc.get("trim_whitespace", self.trim_whitespace)
                    self.auto_capitalize = proc.get("auto_capitalize", self.auto_capitalize)
                    self.add_period = proc.get("add_period", self.add_period)

            # Load UI settings
            if "ui" in config_data:
                self.enable_notifications = config_data["ui"].get(
                    "enable_notifications", self.enable_notifications
                )
                self.show_preview = config_data["ui"].get("show_preview", self.show_preview)
                self.show_recording_indicator = config_data["ui"].get(
                    "show_recording_indicator", self.show_recording_indicator
                )

            # Load performance settings
            if "performance" in config_data:
                self.preload_model = config_data["performance"].get(
                    "preload_model", self.preload_model
                )
                self.use_gpu = config_data["performance"].get("use_gpu", self.use_gpu)
                self.num_threads = config_data["performance"].get(
                    "num_threads", self.num_threads
                )

        except Exception as e:
            raise ValueError(f"Error loading config file: {e}") from e

    def save(self) -> None:
        """Save current configuration to file."""
        config_data: dict[str, Any] = {
            "model": {
                "engine": self.model_engine,
                "model_name": self.model_name,
            },
            "audio": {
                "sample_rate": self.sample_rate,
                "min_recording_duration": self.min_recording_duration,
                "silence_threshold": self.silence_threshold,
                "silence_duration": self.silence_duration,
            },
            "hotkey": {
                "combination": self.hotkey,
            },
            "language": {
                "code": self.language,
                "auto_detect": self.auto_detect_language,
            },
            "clipboard": {
                "auto_paste": self.auto_paste,
                "processing": {
                    "trim_whitespace": self.trim_whitespace,
                    "auto_capitalize": self.auto_capitalize,
                    "add_period": self.add_period,
                },
            },
            "ui": {
                "enable_notifications": self.enable_notifications,
                "show_preview": self.show_preview,
                "show_recording_indicator": self.show_recording_indicator,
            },
            "performance": {
                "preload_model": self.preload_model,
                "use_gpu": self.use_gpu,
                "num_threads": self.num_threads,
            },
        }

        # Ensure directory exists
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        # Write TOML file
        with open(self.config_path, "wb") as f:
            tomli_w.dump(config_data, f)

    def validate(self) -> bool:
        """Validate configuration settings.

        Returns:
            True if configuration is valid

        Raises:
            ValueError: If configuration is invalid
        """
        # Validate model engine
        valid_engines = ["canary", "parakeet", "whisper", "faster-whisper"]
        if self.model_engine not in valid_engines:
            raise ValueError(
                f"Invalid model engine: {self.model_engine}. "
                f"Must be one of: {', '.join(valid_engines)}"
            )

        # Validate audio settings
        if self.sample_rate <= 0:
            raise ValueError(f"Invalid sample_rate: {self.sample_rate}. Must be positive.")

        if self.min_recording_duration < 0:
            raise ValueError(
                f"Invalid min_recording_duration: {self.min_recording_duration}. "
                "Must be non-negative."
            )

        if not (0.0 <= self.silence_threshold <= 1.0):
            raise ValueError(
                f"Invalid silence_threshold: {self.silence_threshold}. "
                "Must be between 0.0 and 1.0."
            )

        if self.silence_duration <= 0:
            raise ValueError(
                f"Invalid silence_duration: {self.silence_duration}. Must be positive."
            )

        # Validate language code (basic check)
        if len(self.language) not in (2, 3):
            raise ValueError(
                f"Invalid language code: {self.language}. "
                "Must be 2 or 3 character ISO code."
            )

        # Validate hotkey format (basic check)
        if not self.hotkey or "<" not in self.hotkey or ">" not in self.hotkey:
            raise ValueError(
                f"Invalid hotkey format: {self.hotkey}. "
                'Expected format like "<ctrl>+<shift>+<space>"'
            )

        return True

    def get_engine_class(self) -> str:
        """Get the engine class name based on configuration.

        Returns:
            Engine class name
        """
        engine_map = {
            "canary": "CanaryEngine",
            "parakeet": "ParakeetEngine",
            "whisper": "WhisperEngine",
            "faster-whisper": "FasterWhisperEngine",
        }
        return engine_map.get(self.model_engine, "CanaryEngine")
