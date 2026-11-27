"""
Settings Manager for mines.root02.
Handles loading, saving, and managing application configuration in local JSON files.
Supports portable mode and user-writable app data directories.
"""

from dataclasses import dataclass, asdict, field
import json
import logging
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger("mines.root02.Settings")


# Default speed presets
DEFAULT_SPEED_PRESETS = {
    "Slow Human": {
        "human_wpm": 35,
        "human_variance_percent": 30,
        "punctuation_pause_ms": 300,
        "paragraph_pause_ms": 600,
    },
    "Normal": {
        "human_wpm": 65,
        "human_variance_percent": 25,
        "punctuation_pause_ms": 220,
        "paragraph_pause_ms": 450,
    },
    "Fast": {
        "human_wpm": 110,
        "human_variance_percent": 15,
        "punctuation_pause_ms": 150,
        "paragraph_pause_ms": 300,
    },
}


@dataclass
class AppSettings:
    # Theme & Appearance
    theme: str = "dark"  # "dark", "light", "system"
    color_accent: str = "blue"  # "blue", "green", "purple"
    remember_window_size: bool = True
    window_width: int = 1100
    window_height: int = 750
    start_minimized: bool = False
    minimize_to_tray: bool = False
    show_floating_hud: bool = True

    # Typing Engine Defaults & General Workflow
    default_mode: str = "human"  # "human", "paste", "fixed", "fast", "macro"
    countdown_seconds: int = 3   # 0, 3, 5, 10
    repeat_count: int = 1        # 1 to 100
    repeat_delay_sec: float = 1.0 # delay between repeats in seconds

    # Speed Area: Human-Paced Mode
    human_wpm: int = 65          # 10 to 300 WPM
    human_variance_percent: int = 25  # 0 to 50%
    punctuation_pause_ms: int = 220  # 50 to 1000 ms
    paragraph_pause_ms: int = 450    # 100 to 2000 ms
    enable_punctuation_pause: bool = True
    enable_paragraph_pause: bool = True
    typo_simulation_enabled: bool = False  # Typo simulation (OFF by default)
    typo_rate_percent: int = 2   # 1% to 10%

    # Speed Area: Fixed-Interval Mode
    fixed_delay_ms: int = 40     # 5 to 1000 ms

    # Speed Area: Fast Sequential Mode
    fast_cps: int = 50           # 10 to 200 CPS
    fast_char_delay_ms: int = 5  # ms delay between chars (fast_delay = 1000 / fast_cps)

    # Speed Area: Macro Mode
    macro_speed_multiplier: float = 1.0  # 0.25x, 0.5x, 1x, 2x, 4x

    # Speed Area: Exact Paste Mode
    paste_wait_before_ms: int = 50       # 20 to 500 ms before Ctrl+V
    paste_wait_after_ms: int = 300       # 100 to 1000 ms before restoring clipboard

    # Presets
    active_speed_preset: str = "Normal"
    custom_speed_presets: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    # Legacy Compatibility
    default_wpm: int = 65
    min_char_delay_ms: int = 15
    max_char_delay_ms: int = 85

    # Global Hotkeys
    hotkey_start: str = "F6"
    hotkey_pause: str = "F7"
    hotkey_stop: str = "Escape"  # Preserved default to maintain existing test assertions
    hotkey_emergency: str = "Ctrl+Shift+Escape"
    hotkey_speed_up: str = "Ctrl+Up"
    hotkey_speed_down: str = "Ctrl+Down"
    global_hotkeys_enabled: bool = True

    # User Preferences
    auto_save: bool = True
    sound_notifications: bool = False
    show_progress_notifications: bool = True
    launch_at_login: bool = False  # Disabled by default, standard user safe


def get_default_data_dir() -> Path:
    """
    Determines the local application data directory strictly inside the application folder.
    All settings, snippets, and statistics reside in [InstallDir]/data.
    Zero cloud, zero telemetry, and zero automatic redirection to AppData or OneDrive.
    If the directory is not writable, raises PermissionError to clearly inform the user.
    """
    if getattr(sys, "frozen", False):
        # Packaged executable mode: current directory is the folder containing the EXE
        current_dir = Path(sys.executable).resolve().parent
    else:
        # Development mode: current directory is the project root
        current_dir = Path(__file__).resolve().parent.parent

    local_data_dir = current_dir / "data"

    try:
        local_data_dir.mkdir(parents=True, exist_ok=True)
        # Test writability
        test_file = local_data_dir / ".write_test"
        test_file.write_text("test", encoding="utf-8")
        test_file.unlink()
        return local_data_dir
    except (OSError, PermissionError) as err:
        error_msg = (
            f"The application data directory '{local_data_dir}' is not writable.\n\n"
            "mines.root02 stores all settings, snippets, and statistics locally inside the installation folder "
            "with zero external redirection to AppData or OneDrive.\n\n"
            "Please ensure the application is installed in a writable location "
            "(such as %LOCALAPPDATA%\\Programs\\mines.root02) or grant write permissions to this directory."
        )
        logger.error(error_msg)
        raise PermissionError(error_msg) from err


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
            # Synchronize legacy fields
            if "default_wpm" in valid_keys and "human_wpm" not in data:
                self.settings.human_wpm = self.settings.default_wpm
            elif "human_wpm" in valid_keys:
                self.settings.default_wpm = self.settings.human_wpm
        except Exception as err:
            logger.error("Failed to load settings from %s, using defaults: %s", self.settings_file, err)
            self.settings = AppSettings()

        return self.settings

    def save(self) -> bool:
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            # Keep legacy default_wpm in sync
            self.settings.default_wpm = self.settings.human_wpm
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
                if k == "default_wpm":
                    self.settings.human_wpm = v
                elif k == "human_wpm":
                    self.settings.default_wpm = v
        return self.save()

    def get_preset(self, name: str) -> Optional[Dict[str, Any]]:
        if name in DEFAULT_SPEED_PRESETS:
            return DEFAULT_SPEED_PRESETS[name]
        return self.settings.custom_speed_presets.get(name)

    def save_custom_preset(self, name: str, preset_data: Dict[str, Any]) -> bool:
        if not name or name in DEFAULT_SPEED_PRESETS:
            return False
        self.settings.custom_speed_presets[name] = preset_data
        return self.save()

    def delete_custom_preset(self, name: str) -> bool:
        if name in self.settings.custom_speed_presets:
            del self.settings.custom_speed_presets[name]
            return self.save()
        return False
