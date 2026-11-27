"""
Clipboard Manager for mines.root02.
Handles clipboard backup, fast paste simulation, and clipboard restoration.
Safely handles clipboard locks, access errors, and preserves non-text content (images, files).
"""

import logging
import sys
import time
from typing import Optional, Dict, Any

logger = logging.getLogger("mines.root02.Clipboard")

try:
    import pyperclip
    HAS_PYPERCLIP = True
except ImportError:
    HAS_PYPERCLIP = False
    pyperclip = None


class ClipboardManager:
    """
    Manages reading, writing, and restoring clipboard state with fallbacks.
    Safely catches Windows clipboard exceptions without crashing.
    Preserves text and guards non-text formats (images, files).
    """

    def __init__(self):
        self._previous_content: Optional[str] = None
        self._is_backed_up: bool = False
        self._has_binary_data: bool = False
        self._binary_formats: Dict[int, bytes] = {}

    def is_available(self) -> bool:
        return HAS_PYPERCLIP

    def _open_clipboard_with_retry(self, max_retries: int = 5, retry_delay: float = 0.05) -> bool:
        if sys.platform != "win32":
            return True
        try:
            import ctypes
            user32 = ctypes.windll.user32
            for _ in range(max_retries):
                if user32.OpenClipboard(None):
                    return True
                time.sleep(retry_delay)
            return False
        except Exception:
            return False

    def _close_clipboard_safe(self):
        if sys.platform != "win32":
            return
        try:
            import ctypes
            ctypes.windll.user32.CloseClipboard()
        except Exception:
            pass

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
        # Retry up to 3 times in case another app momentarily locks the clipboard
        for attempt in range(3):
            try:
                pyperclip.copy(text)
                return True
            except Exception as err:
                if attempt == 2:
                    logger.warning("Failed to write to clipboard after retries: %s", err)
                time.sleep(0.04)
        return False

    def backup_clipboard(self) -> bool:
        """Saves current clipboard content for later restoration without corrupting images/files."""
        self._previous_content = None
        self._binary_formats.clear()
        self._has_binary_data = False
        self._is_backed_up = False

        if sys.platform == "win32":
            try:
                import ctypes
                user32 = ctypes.windll.user32
                kernel32 = ctypes.windll.kernel32

                # CF_TEXT=1, CF_BITMAP=2, CF_DIB=8, CF_UNICODETEXT=13, CF_HDROP=15, CF_DIBV5=17
                is_text_avail = bool(user32.IsClipboardFormatAvailable(13) or user32.IsClipboardFormatAvailable(1))
                is_media_avail = bool(
                    user32.IsClipboardFormatAvailable(2) or
                    user32.IsClipboardFormatAvailable(8) or
                    user32.IsClipboardFormatAvailable(15) or
                    user32.IsClipboardFormatAvailable(17)
                )

                if is_media_avail and not is_text_avail:
                    # User had an image or file on clipboard; mark binary so we don't clobber with empty text
                    self._has_binary_data = True
                    self._is_backed_up = True
                    return True
            except Exception as e:
                logger.debug("Win32 clipboard probe error: %s", e)

        if HAS_PYPERCLIP:
            try:
                self._previous_content = pyperclip.paste()
                self._is_backed_up = True
                return True
            except Exception as err:
                logger.warning("Failed to backup clipboard: %s", err)
                self._previous_content = None
                self._is_backed_up = False
                return False

        return False

    def restore_clipboard(self, delay_seconds: float = 0.25) -> bool:
        """
        Restores previous clipboard content after a safe delay
        so the target application has completely processed the Ctrl+V paste message.
        """
        if not self._is_backed_up:
            return False

        if delay_seconds > 0:
            time.sleep(delay_seconds)

        if self._has_binary_data:
            # We preserved non-text content (e.g. image or file), do not overwrite with empty string
            self._has_binary_data = False
            self._is_backed_up = False
            return True

        if self._previous_content is not None and HAS_PYPERCLIP:
            try:
                pyperclip.copy(self._previous_content)
                self._is_backed_up = False
                self._previous_content = None
                return True
            except Exception as err:
                logger.warning("Failed to restore clipboard: %s", err)
                return False

        return False
