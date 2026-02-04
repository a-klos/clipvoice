"""Base STT engine interface."""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Type, Any
import numpy as np
import time
import logging

logger = logging.getLogger(__name__)


class STTEngine(ABC):
    """Abstract base class for Speech-to-Text engines.

    All STT engine implementations must inherit from this class
    and implement the required methods.
    """

    def __init__(
        self,
        model_name: str,
        device: str = "auto",
        cache_dir: Optional[str] = None,
    ) -> None:
        """Initialize the STT engine.

        Args:
            model_name: Name/path of the model to load
            device: Device to use ("cpu", "cuda", "auto")
            cache_dir: Optional directory for model caching
        """
        self.model_name = model_name
        self.device = device
        self.cache_dir = cache_dir
        self.model: Optional[object] = None
        self.is_loaded = False
        self._load_time: float = 0.0
        self._total_transcriptions: int = 0
        self._total_transcription_time: float = 0.0

    @abstractmethod
    def load_model(self) -> None:
        """Load the STT model into memory.

        This method should handle model initialization and any
        necessary preprocessing setup.
        """
        pass

    @abstractmethod
    def transcribe(self, audio_data: np.ndarray, sample_rate: int = 16000) -> str:
        """Transcribe audio data to text.

        Args:
            audio_data: Audio data as numpy array
            sample_rate: Sample rate of the audio (default: 16000)

        Returns:
            Transcribed text
        """
        pass

    @abstractmethod
    def unload_model(self) -> None:
        """Unload the model from memory and cleanup resources."""
        pass

    def __enter__(self) -> "STTEngine":
        """Context manager entry."""
        self.load_model()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:  # type: ignore
        """Context manager exit."""
        self.unload_model()

    def ensure_loaded(self) -> None:
        """Ensure the model is loaded, load if necessary."""
        if not self.is_loaded:
            logger.info(f"Loading model {self.model_name}...")
            start_time = time.time()
            self.load_model()
            self._load_time = time.time() - start_time
            logger.info(f"Model loaded in {self._load_time:.2f}s")

    def transcribe_with_timing(
        self, audio_data: np.ndarray, sample_rate: int = 16000
    ) -> tuple[str, float]:
        """Transcribe audio and return text with timing information.

        Args:
            audio_data: Audio data as numpy array
            sample_rate: Sample rate of the audio

        Returns:
            Tuple of (transcribed text, transcription time in seconds)
        """
        self.ensure_loaded()

        start_time = time.time()
        text = self.transcribe(audio_data, sample_rate)
        transcription_time = time.time() - start_time

        self._total_transcriptions += 1
        self._total_transcription_time += transcription_time

        logger.debug(
            f"Transcription {self._total_transcriptions}: "
            f"{transcription_time:.2f}s, {len(audio_data)/sample_rate:.2f}s audio"
        )

        return text, transcription_time

    def get_stats(self) -> Dict[str, Any]:
        """Get engine statistics.

        Returns:
            Dictionary with performance statistics
        """
        avg_time = (
            self._total_transcription_time / self._total_transcriptions
            if self._total_transcriptions > 0
            else 0.0
        )

        return {
            "model_name": self.model_name,
            "device": self.device,
            "is_loaded": self.is_loaded,
            "load_time": self._load_time,
            "total_transcriptions": self._total_transcriptions,
            "total_transcription_time": self._total_transcription_time,
            "average_transcription_time": avg_time,
        }

    def reset_stats(self) -> None:
        """Reset performance statistics."""
        self._total_transcriptions = 0
        self._total_transcription_time = 0.0


class ModelCache:
    """Global model cache to avoid reloading models."""

    _cache: Dict[str, STTEngine] = {}

    @classmethod
    def get(cls, key: str) -> Optional[STTEngine]:
        """Get a cached model.

        Args:
            key: Cache key

        Returns:
            Cached STT engine or None
        """
        return cls._cache.get(key)

    @classmethod
    def set(cls, key: str, engine: STTEngine) -> None:
        """Cache a model.

        Args:
            key: Cache key
            engine: STT engine to cache
        """
        cls._cache[key] = engine

    @classmethod
    def clear(cls) -> None:
        """Clear all cached models."""
        for engine in cls._cache.values():
            if engine.is_loaded:
                engine.unload_model()
        cls._cache.clear()

    @classmethod
    def size(cls) -> int:
        """Get number of cached models.

        Returns:
            Number of cached models
        """
        return len(cls._cache)


def create_engine(
    engine_type: str,
    model_name: str,
    device: str = "auto",
    cache_dir: Optional[str] = None,
    use_cache: bool = True,
    language: str = "en",
) -> STTEngine:
    """Factory function to create STT engines.

    Args:
        engine_type: Type of engine ("canary", "parakeet", "whisper", "faster-whisper")
        model_name: Model name/path
        device: Device to use
        cache_dir: Optional cache directory
        use_cache: Whether to use model cache
        language: Language code (default: "en")

    Returns:
        STT engine instance

    Raises:
        ValueError: If engine_type is unknown
    """
    cache_key = f"{engine_type}:{model_name}:{device}:{language}"

    # Check cache first
    if use_cache:
        cached = ModelCache.get(cache_key)
        if cached:
            logger.info(f"Using cached model: {cache_key}")
            return cached

    # Import engines dynamically to avoid import errors if dependencies missing
    engine_class: Optional[Type[STTEngine]] = None

    if engine_type == "canary":
        from clipvoice.stt.engines.canary import CanaryEngine
        engine_class = CanaryEngine
    elif engine_type == "parakeet":
        from clipvoice.stt.engines.parakeet import ParakeetEngine
        engine_class = ParakeetEngine
    elif engine_type == "whisper":
        from clipvoice.stt.engines.whisper import WhisperEngine
        engine_class = WhisperEngine
    elif engine_type == "faster-whisper":
        from clipvoice.stt.engines.faster_whisper import FasterWhisperEngine
        engine_class = FasterWhisperEngine
    else:
        raise ValueError(
            f"Unknown engine type: {engine_type}. "
            f"Valid options: canary, parakeet, whisper, faster-whisper"
        )

    # Create new engine instance with appropriate parameters
    if engine_type in ("whisper", "faster-whisper"):
        engine = engine_class(model_name, language=language)  # type: ignore
    elif engine_type in ("canary", "parakeet"):
        engine = engine_class(model_name, language=language)  # type: ignore
    else:
        engine = engine_class(model_name)  # type: ignore

    engine.device = device
    engine.cache_dir = cache_dir

    # Cache it
    if use_cache:
        ModelCache.set(cache_key, engine)

    return engine
