"""Clipboard operations using pyperclip."""

import pyperclip
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ClipboardManager:
    """Manages clipboard operations.

    Features:
    - Copy text to clipboard
    - Verify clipboard content
    - Handle clipboard access errors
    - Text post-processing options
    """

    def __init__(
        self,
        trim_whitespace: bool = True,
        auto_capitalize: bool = True,
        add_period: bool = False,
    ) -> None:
        """Initialize the clipboard manager.

        Args:
            trim_whitespace: Remove extra whitespace
            auto_capitalize: Capitalize first letter
            add_period: Add period at end if missing
        """
        self.trim_whitespace = trim_whitespace
        self.auto_capitalize = auto_capitalize
        self.add_period = add_period

    def process_text(self, text: str) -> str:
        """Process text according to configuration.

        Args:
            text: Text to process

        Returns:
            Processed text
        """
        if not text:
            return text

        # Trim whitespace
        if self.trim_whitespace:
            text = text.strip()

        # Auto-capitalize first letter
        if self.auto_capitalize and text:
            text = text[0].upper() + text[1:]

        # Add period at end if missing
        if self.add_period and text and text[-1] not in ".!?":
            text = text + "."

        return text

    def copy_to_clipboard(self, text: str, process: bool = True) -> bool:
        """Copy text to system clipboard.

        Args:
            text: Text to copy to clipboard
            process: Apply text processing (default: True)

        Returns:
            True if successful, False otherwise
        """
        try:
            if process:
                text = self.process_text(text)

            pyperclip.copy(text)
            logger.info(f"Copied to clipboard: {text[:50]}...")
            return True

        except Exception as e:
            logger.error(f"Failed to copy to clipboard: {e}")
            return False

    def get_clipboard_content(self) -> Optional[str]:
        """Get current clipboard content.

        Returns:
            Clipboard text content, or None if unavailable
        """
        try:
            content = pyperclip.paste()
            return content if content else None

        except Exception as e:
            logger.error(f"Failed to get clipboard content: {e}")
            return None

    def verify_clipboard(self, expected_text: str) -> bool:
        """Verify clipboard contains expected text.

        Args:
            expected_text: Expected clipboard content

        Returns:
            True if clipboard matches expected text
        """
        try:
            current = self.get_clipboard_content()
            return current == expected_text

        except Exception as e:
            logger.error(f"Failed to verify clipboard: {e}")
            return False

    def append_to_clipboard(self, text: str, separator: str = "\n") -> bool:
        """Append text to current clipboard content.

        Args:
            text: Text to append
            separator: Separator between old and new content (default: newline)

        Returns:
            True if successful, False otherwise
        """
        try:
            current = self.get_clipboard_content()
            if current:
                new_content = current + separator + text
            else:
                new_content = text

            return self.copy_to_clipboard(new_content, process=False)

        except Exception as e:
            logger.error(f"Failed to append to clipboard: {e}")
            return False

    def clear_clipboard(self) -> bool:
        """Clear the clipboard.

        Returns:
            True if successful, False otherwise
        """
        try:
            pyperclip.copy("")
            logger.info("Clipboard cleared")
            return True

        except Exception as e:
            logger.error(f"Failed to clear clipboard: {e}")
            return False

    def is_clipboard_empty(self) -> bool:
        """Check if clipboard is empty.

        Returns:
            True if clipboard is empty or contains only whitespace
        """
        content = self.get_clipboard_content()
        return not content or not content.strip()
