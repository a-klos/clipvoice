"""Faster-Whisper STT engine implementation."""

import numpy as np
from clipvoice.stt.model import STTEngine


class FasterWhisperEngine(STTEngine):
    """Faster-Whisper STT engine using CTranslate2.

    Optimized Whisper implementation with lower memory
    footprint and faster inference.
    """

    def __init__(self, model_name: str = "large-v3") -> None:
        """Initialize Faster-Whisper engine.

        Args:
            model_name: Model size (tiny, base, small, medium, large-v3)
        """
        super().__init__(model_name)

    def load_model(self) -> None:
        """Load the Faster-Whisper model."""
        # TODO: Implement model loading using faster-whisper library
        self.is_loaded = True

    def transcribe(self, audio_data: np.ndarray, sample_rate: int = 16000) -> str:
        """Transcribe audio using Faster-Whisper model.

        Args:
            audio_data: Audio data (16kHz mono recommended)
            sample_rate: Sample rate of audio

        Returns:
            Transcribed text
        """
        # TODO: Implement transcription
        return ""

    def unload_model(self) -> None:
        """Unload the Faster-Whisper model."""
        self.model = None
        self.is_loaded = False
