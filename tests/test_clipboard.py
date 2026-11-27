"""
Unit tests for Clipboard Manager.
Tests clipboard backup, text injection, restoration, and fallback behavior.
"""

import unittest
from app.clipboard_manager import ClipboardManager


class TestClipboard(unittest.TestCase):

    def setUp(self):
        self.clip = ClipboardManager()

    def test_clipboard_initialization(self):
        self.assertIsNotNone(self.clip)
        self.assertFalse(self.clip._is_backed_up)
        self.assertIsNone(self.clip._previous_content)

    def test_backup_and_restore_cycle(self):
        if not self.clip.is_available():
            self.skipTest("pyperclip not installed in environment, skipping live clipboard test")

        # Test if the execution environment permits clipboard read and write operations
        if not self.clip.set_text("CLIPBOARD_SANITY_CHECK") or self.clip.get_text() != "CLIPBOARD_SANITY_CHECK":
            self.skipTest("Clipboard station not accessible in current execution environment")

        original_text = "ORIGINAL_PRESERVED_CLIPBOARD_TEXT_123"
        self.clip.set_text(original_text)

        # Backup
        self.assertTrue(self.clip.backup_clipboard())
        self.assertTrue(self.clip._is_backed_up)

        # Overwrite with typing payload
        payload = "TEMPORARY_PAYLOAD_TO_PASTE"
        self.clip.set_text(payload)
        self.assertEqual(self.clip.get_text(), payload)

        # Restore
        self.assertTrue(self.clip.restore_clipboard(delay_seconds=0.01))
        self.assertFalse(self.clip._is_backed_up)
        self.assertEqual(self.clip.get_text(), original_text)

    def test_restore_without_backup_returns_false(self):
        self.assertFalse(self.clip.restore_clipboard())


if __name__ == "__main__":
    unittest.main()
