"""
Unit tests for Settings Manager.
Tests configuration persistence, safe defaults, updates, and corrupt file recovery.
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from app.settings_manager import SettingsManager, AppSettings


class TestSettingsManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.mgr = SettingsManager(data_dir=self.temp_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_default_values(self):
        s = self.mgr.settings
        self.assertEqual(s.theme, "dark")
        self.assertEqual(s.default_mode, "human")
        self.assertEqual(s.hotkey_start, "F6")
        self.assertEqual(s.hotkey_pause, "F7")
        self.assertEqual(s.hotkey_stop, "Escape")
        self.assertEqual(s.hotkey_emergency, "Ctrl+Shift+Escape")
        self.assertFalse(s.launch_at_login)  # Safe standard user default

    def test_update_and_persist(self):
        self.mgr.update(theme="light", default_wpm=95, countdown_seconds=5)
        self.assertEqual(self.mgr.settings.theme, "light")
        self.assertEqual(self.mgr.settings.default_wpm, 95)
        self.assertEqual(self.mgr.settings.countdown_seconds, 5)

        # Reload from file to ensure persistence
        new_instance = SettingsManager(data_dir=self.temp_dir)
        self.assertEqual(new_instance.settings.theme, "light")
        self.assertEqual(new_instance.settings.default_wpm, 95)
        self.assertEqual(new_instance.settings.countdown_seconds, 5)

    def test_corrupt_file_graceful_recovery(self):
        settings_file = self.temp_dir / "settings.json"
        settings_file.write_text("{ corrupt json data ::: [ ]", encoding="utf-8")

        recovered = SettingsManager(data_dir=self.temp_dir)
        # Should gracefully fallback to defaults without throwing exception
        self.assertEqual(recovered.settings.theme, "dark")
        self.assertEqual(recovered.settings.hotkey_start, "F6")


if __name__ == "__main__":
    unittest.main()
