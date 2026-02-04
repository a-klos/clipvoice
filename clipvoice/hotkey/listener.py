"""Global hotkey listener using pynput."""

from typing import Callable, Optional, Dict
from pynput import keyboard
import logging
import threading

logger = logging.getLogger(__name__)


class HotkeyListener:
    """Global hotkey listener for triggering voice recording.

    Features:
    - Cross-platform hotkey support
    - Configurable key combinations
    - Push-to-talk mode (press and hold)
    """

    def __init__(
        self,
        hotkey_combination: str = "<ctrl>+<shift>+<space>",
        on_press_callback: Optional[Callable[[], None]] = None,
        on_release_callback: Optional[Callable[[], None]] = None,
    ) -> None:
        """Initialize the hotkey listener.

        Args:
            hotkey_combination: Hotkey combination string (e.g., "<ctrl>+<shift>+<space>")
            on_press_callback: Callback when hotkey is pressed
            on_release_callback: Callback when hotkey is released
        """
        self.hotkey_combination = hotkey_combination
        self.on_press_callback = on_press_callback
        self.on_release_callback = on_release_callback

        self.is_listening = False
        self._listener: Optional[keyboard.GlobalHotKeys] = None
        self._hotkey_pressed = False
        self._hotkeys: Dict[str, Callable[[], None]] = {}
        self._lock = threading.Lock()

        # Register the primary hotkey
        self._register_internal(hotkey_combination, self._on_hotkey_activate)

    def _on_hotkey_activate(self) -> None:
        """Internal callback when hotkey is activated."""
        with self._lock:
            if not self._hotkey_pressed:
                self._hotkey_pressed = True
                logger.debug(f"Hotkey pressed: {self.hotkey_combination}")
                if self.on_press_callback:
                    threading.Thread(
                        target=self.on_press_callback, daemon=True
                    ).start()

    def _on_hotkey_release(self, key: keyboard.Key) -> None:
        """Internal callback when any key is released."""
        # This is called for every key release, so we need to check
        # if it's part of our hotkey combination
        with self._lock:
            if self._hotkey_pressed:
                # Check if this release means the hotkey combo is no longer active
                # For simplicity, we trigger release callback on any key release
                # after the hotkey was pressed
                self._hotkey_pressed = False
                logger.debug(f"Hotkey released: {self.hotkey_combination}")
                if self.on_release_callback:
                    threading.Thread(
                        target=self.on_release_callback, daemon=True
                    ).start()

    def _register_internal(
        self, combination: str, callback: Callable[[], None]
    ) -> None:
        """Register a hotkey internally.

        Args:
            combination: Hotkey combination string
            callback: Callback function
        """
        self._hotkeys[combination] = callback

    def start(self) -> None:
        """Start listening for hotkey events."""
        if self.is_listening:
            logger.warning("Hotkey listener already running")
            return

        try:
            # Create global hotkey listener
            self._listener = keyboard.GlobalHotKeys(self._hotkeys)
            self._listener.start()

            # Start a regular listener for key releases
            if self.on_release_callback:
                self._release_listener = keyboard.Listener(
                    on_release=self._on_hotkey_release
                )
                self._release_listener.start()

            self.is_listening = True
            logger.info(f"Hotkey listener started: {self.hotkey_combination}")

        except Exception as e:
            logger.error(f"Failed to start hotkey listener: {e}")
            raise

    def stop(self) -> None:
        """Stop listening for hotkey events."""
        if not self.is_listening:
            return

        try:
            if self._listener:
                self._listener.stop()
                self._listener = None

            if hasattr(self, "_release_listener"):
                self._release_listener.stop()
                delattr(self, "_release_listener")

            self.is_listening = False
            self._hotkey_pressed = False
            logger.info("Hotkey listener stopped")

        except Exception as e:
            logger.error(f"Error stopping hotkey listener: {e}")

    def register_hotkey(
        self,
        combination: str,
        on_press: Optional[Callable[[], None]] = None,
        on_release: Optional[Callable[[], None]] = None,
    ) -> None:
        """Register a new hotkey combination.

        Note: This requires restarting the listener to take effect.

        Args:
            combination: Hotkey combination string (e.g., "<ctrl>+<alt>+p")
            on_press: Callback when hotkey is pressed
            on_release: Callback when hotkey is released
        """
        was_listening = self.is_listening

        if was_listening:
            self.stop()

        if on_press:
            self._register_internal(combination, on_press)

        if on_release:
            logger.warning(
                "Release callbacks for additional hotkeys not fully supported"
            )

        if was_listening:
            self.start()

        logger.info(f"Registered hotkey: {combination}")

    def is_hotkey_pressed(self) -> bool:
        """Check if the hotkey is currently pressed.

        Returns:
            True if hotkey is pressed
        """
        with self._lock:
            return self._hotkey_pressed

    def __enter__(self) -> "HotkeyListener":
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:  # type: ignore
        """Context manager exit."""
        self.stop()
