"""NVIDIA Canary STT engine implementation using NeMo."""

import numpy as np
import logging
from typing import Optional, Any
from clipvoice.stt.model import STTEngine

logger = logging.getLogger(__name__)


class CanaryEngine(STTEngine):
    """NVIDIA Canary 1B STT engine.

    Best-in-class multilingual transcription and translation using NVIDIA NeMo.
    Supports 4 languages (English, German, French, Spanish) with translation.
    Requires CUDA-capable GPU for optimal performance.
    """

    # Map short names to full model names
    MODEL_MAP = {
        "nvidia/canary-1b": "nvidia/canary-1b",
        "nvidia/canary-1b-flash": "nvidia/canary-1b-flash",
        "nvidia/canary-1b-v2": "nvidia/canary-1b-v2",
        "canary-1b": "nvidia/canary-1b",
        "canary-flash": "nvidia/canary-1b-flash",
    }

    def __init__(
        self,
        model_name: str = "nvidia/canary-1b",
        device: str = "auto",
        cache_dir: Optional[str] = None,
        task: str = "asr",
        language: str = "en",
    ) -> None:
        """Initialize Canary engine.

        Args:
            model_name: Model identifier (default: nvidia/canary-1b)
            device: Device to use ("cpu", "cuda", "auto")
            cache_dir: Optional cache directory
            task: Task type ("asr" for transcribe, "s2t_translation" for translate)
            language: Language code (en, de, fr, es)
        """
        # Map to full model name if needed
        self.nemo_model_name = self.MODEL_MAP.get(model_name, model_name)
        super().__init__(model_name, device, cache_dir)
        self.task = task
        self.language = language

    def load_model(self) -> None:
        """Load the Canary model using NeMo."""
        if self.is_loaded:
            logger.warning("Model already loaded")
            return

        try:
            from nemo.collections.asr.models import EncDecMultiTaskModel
            import torch

            logger.info(f"Loading Canary model via NeMo: {self.nemo_model_name}")

            # Determine device
            if self.device == "auto":
                device = "cuda" if torch.cuda.is_available() else "cpu"
            else:
                device = self.device

            # Load Canary model from pretrained
            self.model = EncDecMultiTaskModel.from_pretrained(
                model_name=self.nemo_model_name
            )

            if device == "cuda":
                self.model.cuda()  # type: ignore
            else:
                self.model.cpu()  # type: ignore

            self.model.eval()  # type: ignore

            # Update decode params for faster inference
            decode_cfg = self.model.cfg.decoding  # type: ignore
            decode_cfg.beam.beam_size = 1
            self.model.change_decoding_strategy(decode_cfg)  # type: ignore

            self.device = device
            self.is_loaded = True

            logger.info(f"Canary model loaded successfully on {device}")

        except ImportError as e:
            raise ImportError(
                "NeMo toolkit is required for Canary engine. "
                "Install with: poetry install --with ml --with nemo\n"
                "Or: pip install nemo_toolkit['all']"
            ) from e
        except Exception as e:
            logger.error(f"Failed to load Canary model: {e}")
            logger.info(
                f"Available models: {list(self.MODEL_MAP.keys())}\n"
                f"Trying to load: {self.nemo_model_name}"
            )
            raise

    def transcribe(self, audio_data: np.ndarray, sample_rate: int = 16000) -> str:
        """Transcribe audio using Canary model.

        Args:
            audio_data: Audio data (16kHz mono recommended)
            sample_rate: Sample rate of audio

        Returns:
            Transcribed text
        """
        if not self.is_loaded or not self.model:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        try:
            import torch
            import tempfile
            import soundfile as sf

            # Ensure audio is float32 numpy array
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)

            # Normalize audio if needed
            if np.abs(audio_data).max() > 1.0:
                audio_data = audio_data / np.abs(audio_data).max()

            # NeMo expects file paths, so write to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                sf.write(tmp.name, audio_data, sample_rate)
                tmp_path = tmp.name

            # Prepare task and language prompt
            # Format: "transcribe|<lang>" or "translate|<lang>"
            prompt = f"{self.task}|{self.language}"

            # Transcribe with prompt
            transcription = self.model.transcribe(  # type: ignore
                [tmp_path],
                batch_size=1,
            )[0]

            # Clean up temp file
            import os
            os.unlink(tmp_path)

            # NeMo sometimes returns a list, ensure we get a string
            if isinstance(transcription, list):
                transcription = transcription[0] if transcription else ""

            # Ensure it's a string
            transcription = str(transcription).strip()

            logger.debug(f"Transcription: {transcription}")
            return transcription

        except ImportError as e:
            raise ImportError(
                "soundfile is required for audio handling. "
                "Install with: pip install soundfile"
            ) from e
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise

    def unload_model(self) -> None:
        """Unload the Canary model and free memory."""
        if not self.is_loaded:
            return

        try:
            if self.model:
                # Move to CPU and delete
                self.model.cpu()  # type: ignore
                del self.model
                self.model = None

            # Clear CUDA cache if available
            try:
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except ImportError:
                pass

            self.is_loaded = False
            logger.info("Canary model unloaded")

        except Exception as e:
            logger.error(f"Error unloading model: {e}")
