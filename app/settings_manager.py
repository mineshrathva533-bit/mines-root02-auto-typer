"""
Settings Manager for Mines.Root02.
Handles loading, saving, and managing application configuration in local JSON files.
Supports portable mode and user-writable app data directories.
"""

from dataclasses import dataclass, asdict, field
import json
import logging
import os
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger("Mines.Root02.Settings")


@dataclass
class AppSettings:
    # Theme & Appearance
    theme: str = "dark"  # "dark", "light", "system"
    color_accent: str = "blue"  # "blue", "green", "purple"
    remember_window_size: bool = True
    window_width: int = 1100
    window_height: int = 750
    start_minimized: bool = False

    # Typing Engine Defaults
    default_mode: str = "human"  # "human", "paste", "fixed", "fast", "macro"
    default_wpm: int = 65
    min_char_delay_ms: int = 15
    max_char_delay_ms: int = 85
    fixed_delay_ms: int = 40
    fast_char_delay_ms: int = 5
    punctuation_pause_ms: int = 220
    paragraph_pause_ms: int = 450
    enable_punctuation_pause: bool = True
    enable_paragraph_pause: bool = True
    countdown_seconds: int = 3

    # Global Hotkeys
    hotkey_start: str = "F6"
    hotkey_pause: str = "F7"
    hotkey_stop: str = "Escape"
    hotkey_emergency: str = "Ctrl+Shift+Escape"
    global_hotkeys_enabled: bool = True

    # User Preferences
    auto_save: bool = True
    sound_notifications: bool = False
    show_progress_notifications: bool = True
    launch_at_login: bool = False  # Disabled by default, standard user safe


def get_default_data_dir() -> Path:
    """
    Determines user-writable data directory.
    Prefers portable data directory if writable, otherwise uses %APPDATA%/Mines.Root02.
    """
    # Check for portable data directory next to executable/script
    current_dir = Path(__file__).resolve().parent.parent
    portable_data_dir = current_dir / "data"

    try:
        portable_data_dir.mkdir(parents=True, exist_ok=True)
        # Test writability
        test_file = portable_data_dir / ".write_test"
        test_file.write_text("test")
        test_file.unlink()
        return portable_data_dir
    except (OSError, PermissionError):
        pass

    # Fall back to Windows APPDATA or home directory
    appdata = os.environ.get("APPDATA")
    if appdata:
        base_dir = Path(appdata) / "Mines.Root02"
        # Backward compatibility: check if old dir exists and migrate or use
        old_dir = Path(appdata) / "Minesh.Root02"
        if not base_dir.exists() and old_dir.exists():
            try:
                base_dir.mkdir(parents=True, exist_ok=True)
                for item in old_dir.iterdir():
                    if item.is_file():
                        (base_dir / item.name).write_bytes(item.read_bytes())
            except Exception:
                pass
    else:
        base_dir = Path.home() / ".mines_root02"

    base_dir.mkdir(parents=True, exist_ok=True)
    return base_dir


class SettingsManager:
    """
    Manages loading and saving AppSettings to JSON.
    """

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or get_default_data_dir()
        self.settings_file = self.data_dir / "settings.json"
        self.settings: AppSettings = AppSettings()
        self.load()

    def load(self) -> AppSettings:
        if not self.settings_file.exists():
            self.settings = AppSettings()
            self.save()
            return self.settings

        try:
            with open(self.settings_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Filter unknown keys to prevent crashes on version upgrades
            valid_keys = {k: v for k, v in data.items() if hasattr(AppSettings, k)}
            self.settings = AppSettings(**valid_keys)
        except Exception as err:
            logger.error("Failed to load settings from %s, using defaults: %s", self.settings_file, err)
            self.settings = AppSettings()

        return self.settings

    def save(self) -> bool:
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(asdict(self.settings), f, indent=2)
            return True
        except Exception as err:
            logger.error("Failed to save settings to %s: %s", self.settings_file, err)
            return False

    def update(self, **kwargs) -> bool:
        for k, v in kwargs.items():
            if hasattr(self.settings, k):
                setattr(self.settings, k, v)
        return self.save()
