"""System notifications."""

from typing import Optional


class NotificationManager:
    """Manages system notifications.

    Features:
    - Recording start/stop notifications
    - Transcription completion notifications
    - Error notifications
    - Text preview in notifications
    """

    def __init__(self, enable_notifications: bool = True) -> None:
        """Initialize notification manager.

        Args:
            enable_notifications: Enable/disable notifications
        """
        self.enabled = enable_notifications

    def notify_recording_started(self) -> None:
        """Show notification that recording has started."""
        # TODO: Implement using plyer or platform-specific library
        pass

    def notify_recording_stopped(self) -> None:
        """Show notification that recording has stopped."""
        # TODO: Implement notification
        pass

    def notify_transcription_complete(self, text: str) -> None:
        """Show notification with transcribed text preview.

        Args:
            text: Transcribed text to show
        """
        # TODO: Implement notification with text preview
        pass

    def notify_error(self, error_message: str) -> None:
        """Show error notification.

        Args:
            error_message: Error message to display
        """
        # TODO: Implement error notification
        pass

    def show_notification(
        self,
        title: str,
        message: str,
        icon: Optional[str] = None
    ) -> None:
        """Show a generic notification.

        Args:
            title: Notification title
            message: Notification message
            icon: Optional icon path
        """
        # TODO: Implement generic notification
        pass
