"""Audio recording functionality using sounddevice."""

import numpy as np
import sounddevice as sd
from typing import Optional, Callable
import threading
import time


class AudioRecorder:
    """Records audio from microphone using sounddevice.

    Features:
    - Configurable sample rate (16kHz default for STT)
    - Real-time audio buffering
    - Voice Activity Detection (VAD)
    - Stop recording on silence detection
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        dtype: str = "float32",
        silence_threshold: float = 0.01,
        silence_duration: float = 1.0,
        min_recording_duration: float = 0.5,
    ) -> None:
        """Initialize the audio recorder.

        Args:
            sample_rate: Sample rate in Hz (default: 16000)
            channels: Number of audio channels (default: 1 for mono)
            dtype: Audio data type (default: "float32")
            silence_threshold: RMS threshold for silence detection (default: 0.01)
            silence_duration: Duration of silence in seconds before auto-stop (default: 1.0)
            min_recording_duration: Minimum recording duration in seconds (default: 0.5)
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.dtype = dtype
        self.silence_threshold = silence_threshold
        self.silence_duration = silence_duration
        self.min_recording_duration = min_recording_duration

        self.is_recording = False
        self.audio_buffer: list[np.ndarray] = []
        self.stream: Optional[sd.InputStream] = None
        self.recording_start_time: float = 0.0
        self.last_sound_time: float = 0.0
        self._lock = threading.Lock()
        self._stop_event = threading.Event()

    def _audio_callback(
        self,
        indata: np.ndarray,
        frames: int,
        time_info: object,
        status: sd.CallbackFlags,
    ) -> None:
        """Callback function for sounddevice stream.

        Args:
            indata: Input audio data
            frames: Number of frames
            time_info: Time information
            status: Status flags
        """
        if status:
            print(f"Audio callback status: {status}")

        with self._lock:
            if self.is_recording:
                # Copy data to buffer
                audio_chunk = indata.copy()
                self.audio_buffer.append(audio_chunk)

                # Calculate RMS for voice activity detection
                rms = np.sqrt(np.mean(audio_chunk**2))

                # Update last sound time if audio detected
                if rms > self.silence_threshold:
                    self.last_sound_time = time.time()

    def _check_silence(self) -> bool:
        """Check if silence duration threshold has been exceeded.

        Returns:
            True if silence threshold exceeded
        """
        if not self.is_recording:
            return False

        current_time = time.time()
        recording_duration = current_time - self.recording_start_time

        # Don't stop if minimum duration not met
        if recording_duration < self.min_recording_duration:
            return False

        # Check if silence duration exceeded
        silence_time = current_time - self.last_sound_time
        return silence_time >= self.silence_duration

    def start_recording(
        self,
        auto_stop_on_silence: bool = True,
        on_silence_callback: Optional[Callable[[], None]] = None,
    ) -> None:
        """Start recording audio from the microphone.

        Args:
            auto_stop_on_silence: Automatically stop when silence detected
            on_silence_callback: Optional callback when silence is detected
        """
        with self._lock:
            if self.is_recording:
                return

            self.is_recording = True
            self.audio_buffer = []
            self.recording_start_time = time.time()
            self.last_sound_time = time.time()
            self._stop_event.clear()

        # Start sounddevice input stream
        self.stream = sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=self.dtype,
            callback=self._audio_callback,
        )
        self.stream.start()

        # Start silence detection thread if auto-stop enabled
        if auto_stop_on_silence:
            silence_thread = threading.Thread(
                target=self._silence_monitor,
                args=(on_silence_callback,),
                daemon=True,
            )
            silence_thread.start()

    def _silence_monitor(self, callback: Optional[Callable[[], None]] = None) -> None:
        """Monitor for silence and auto-stop recording.

        Args:
            callback: Optional callback when silence detected
        """
        while self.is_recording and not self._stop_event.is_set():
            if self._check_silence():
                if callback:
                    callback()
                self.stop_recording()
                break
            time.sleep(0.1)

    def stop_recording(self) -> Optional[np.ndarray]:
        """Stop recording and return the recorded audio.

        Returns:
            Recorded audio as numpy array, or None if no audio was recorded
        """
        self._stop_event.set()

        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

        with self._lock:
            self.is_recording = False

            if self.audio_buffer:
                # Concatenate all audio chunks
                audio_data = np.concatenate(self.audio_buffer, axis=0)
                # Convert from 2D (frames, channels) to 1D if mono
                if self.channels == 1 and audio_data.ndim > 1:
                    audio_data = audio_data.flatten()
                return audio_data

            return None

    def get_audio_data(self) -> Optional[np.ndarray]:
        """Get the current audio buffer without stopping recording.

        Returns:
            Audio data as numpy array, or None if buffer is empty
        """
        with self._lock:
            if self.audio_buffer:
                audio_data = np.concatenate(self.audio_buffer, axis=0)
                if self.channels == 1 and audio_data.ndim > 1:
                    audio_data = audio_data.flatten()
                return audio_data
            return None

    def get_recording_duration(self) -> float:
        """Get current recording duration in seconds.

        Returns:
            Recording duration in seconds
        """
        if not self.is_recording:
            return 0.0
        return time.time() - self.recording_start_time

    def __enter__(self) -> "AudioRecorder":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:  # type: ignore
        """Context manager exit."""
        if self.is_recording:
            self.stop_recording()
