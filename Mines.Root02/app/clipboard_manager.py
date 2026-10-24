"""
Clipboard Manager for Mines.Root02.
Handles clipboard backup, fast paste simulation, and clipboard restoration.
Safely handles clipboard locks and access errors.
"""

import time
import logging
from typing import Optional

logger = logging.getLogger("Mines.Root02.Clipboard")

try:
    import pyperclip
    HAS_PYPERCLIP = True
except ImportError:
    HAS_PYPERCLIP = False
    pyperclip = None


class ClipboardManager:
    """
    Manages reading, writing, and restoring clipboard state with fallbacks.
    """

    def __init__(self):
        self._previous_content: Optional[str] = None
        self._is_backed_up: bool = False

    def is_available(self) -> bool:
        return HAS_PYPERCLIP

    def get_text(self) -> str:
        if not HAS_PYPERCLIP:
            return ""
        try:
            return pyperclip.paste()
        except Exception as err:
            logger.warning("Failed to read from clipboard: %s", err)
            return ""

    def set_text(self, text: str) -> bool:
        if not HAS_PYPERCLIP:
            return False
        try:
            pyperclip.copy(text)
            return True
        except Exception as err:
            logger.warning("Failed to write to clipboard: %s", err)
            return False

    def backup_clipboard(self) -> bool:
        """Saves current clipboard content for later restoration."""
        if not HAS_PYPERCLIP:
            return False
        try:
            self._previous_content = pyperclip.paste()
            self._is_backed_up = True
            return True
        except Exception as err:
            logger.warning("Failed to backup clipboard: %s", err)
            self._previous_content = None
            self._is_backed_up = False
            return False

    def restore_clipboard(self, delay_seconds: float = 0.1) -> bool:
        """
        Restores previous clipboard content after a brief delay
        so the target application has had time to process the Ctrl+V paste message.
        """
        if not self._is_backed_up or self._previous_content is None or not HAS_PYPERCLIP:
            return False

        if delay_seconds > 0:
            time.sleep(delay_seconds)

        try:
            pyperclip.copy(self._previous_content)
            self._is_backed_up = False
            self._previous_content = None
            return True
        except Exception as err:
            logger.warning("Failed to restore clipboard: %s", err)
            return False
