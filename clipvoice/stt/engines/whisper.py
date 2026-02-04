"""OpenAI Whisper STT engine implementation."""

import numpy as np
import logging
from typing import Optional, Any
from clipvoice.stt.model import STTEngine

logger = logging.getLogger(__name__)


class WhisperEngine(STTEngine):
    """OpenAI Whisper STT engine.

    Supports various Whisper models including distil-whisper
    for faster inference.
    """

    def __init__(
        self,
        model_name: str = "distil-whisper/distil-large-v3",
        device: str = "auto",
        cache_dir: Optional[str] = None,
        language: str = "en",
    ) -> None:
        """Initialize Whisper engine.

        Args:
            model_name: Model identifier (default: distil-whisper/distil-large-v3)
            device: Device to use ("cpu", "cuda", "auto")
            cache_dir: Optional cache directory
            language: Language code (e.g., "en", "es", "fr")
        """
        super().__init__(model_name, device, cache_dir)
        self.pipeline: Optional[Any] = None
        self.language = language

    def load_model(self) -> None:
        """Load the Whisper model using transformers pipeline."""
        if self.is_loaded:
            logger.warning("Model already loaded")
            return

        try:
            from transformers import pipeline
            import torch

            logger.info(f"Loading Whisper model: {self.model_name}")

            # Determine device
            if self.device == "auto":
                device = "cuda:0" if torch.cuda.is_available() else "cpu"
            else:
                device = self.device if self.device == "cpu" else f"{self.device}:0"

            # Determine dtype
            torch_dtype = torch.float16 if "cuda" in device else torch.float32

            # Create pipeline
            self.pipeline = pipeline(
                "automatic-speech-recognition",
                model=self.model_name,
                torch_dtype=torch_dtype,
                device=device,
                model_kwargs={"cache_dir": self.cache_dir} if self.cache_dir else {},
            )

            self.device = device
            self.is_loaded = True

            logger.info(f"Whisper model loaded successfully on {device}")

        except ImportError as e:
            raise ImportError(
                "transformers and torch are required for Whisper engine. "
                "Install with: poetry install --with ml"
            ) from e
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise

    def transcribe(self, audio_data: np.ndarray, sample_rate: int = 16000) -> str:
        """Transcribe audio using Whisper model.

        Args:
            audio_data: Audio data (16kHz mono recommended)
            sample_rate: Sample rate of audio

        Returns:
            Transcribed text
        """
        if not self.is_loaded or not self.pipeline:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        try:
            # Ensure audio is float32 numpy array
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)

            # Normalize audio if needed
            if np.abs(audio_data).max() > 1.0:
                audio_data = audio_data / np.abs(audio_data).max()

            # Transcribe using pipeline with language specified
            result = self.pipeline(
                audio_data,
                chunk_length_s=30,
                batch_size=8,
                return_timestamps=False,
                generate_kwargs={"language": self.language, "task": "transcribe"},
            )

            transcription = result["text"].strip()

            logger.debug(f"Transcription: {transcription}")
            return transcription

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise

    def unload_model(self) -> None:
        """Unload the Whisper model and free memory."""
        if not self.is_loaded:
            return

        try:
            if self.pipeline:
                # Delete pipeline
                del self.pipeline
                self.pipeline = None

            # Clear CUDA cache if available
            try:
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except ImportError:
                pass

            self.is_loaded = False
            logger.info("Whisper model unloaded")

        except Exception as e:
            logger.error(f"Error unloading model: {e}")
