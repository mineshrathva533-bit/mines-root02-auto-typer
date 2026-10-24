"""
Global Hotkey Manager for Mines.Root02.
Uses pynput to listen for global hotkeys across Windows applications.
Handles duplicate shortcuts, registration failures, and safe modifier releases.
"""

import logging
from typing import Callable, Dict, Optional

logger = logging.getLogger("Mines.Root02.Hotkeys")

try:
    from pynput import keyboard
    HAS_PYNPUT = True
except ImportError:
    HAS_PYNPUT = False
    keyboard = None


def normalize_hotkey_format(hk: str) -> str:
    """Normalizes UI hotkey strings into pynput format (e.g. 'Ctrl+Shift+Escape' -> '<ctrl>+<shift>+<esc>')."""
    mapping = {
        "ctrl": "<ctrl>",
        "shift": "<shift>",
        "alt": "<alt>",
        "escape": "<esc>",
        "esc": "<esc>",
        "f1": "<f1>",
        "f2": "<f2>",
        "f3": "<f3>",
        "f4": "<f4>",
        "f5": "<f5>",
        "f6": "<f6>",
        "f7": "<f7>",
        "f8": "<f8>",
        "f9": "<f9>",
        "f10": "<f10>",
        "f11": "<f11>",
        "f12": "<f12>",
        "enter": "<enter>",
        "space": "<space>",
        "tab": "<tab>",
    }

    tokens = [t.strip().lower() for t in hk.replace("+", " ").split()]
    parsed = []
    for t in tokens:
        if t in mapping:
            parsed.append(mapping[t])
        elif len(t) == 1:
            parsed.append(t)
        else:
            parsed.append(f"<{t}>")
    return "+".join(parsed)


class HotkeyManager:
    """
    Manages global keyboard shortcuts with error handling and fallback reporting.
    """

    def __init__(
        self,
        on_start: Optional[Callable[[], None]] = None,
        on_toggle_pause: Optional[Callable[[], None]] = None,
        on_stop: Optional[Callable[[], None]] = None,
        on_emergency_stop: Optional[Callable[[], None]] = None,
    ):
        self.on_start = on_start
        self.on_toggle_pause = on_toggle_pause
        self.on_stop = on_stop
        self.on_emergency_stop = on_emergency_stop

        self._hotkey_listener: Optional[Any] = None
        self._is_active: bool = False
        self.last_registration_error: Optional[str] = None

    def start_listening(
        self,
        start_hk: str = "F6",
        pause_hk: str = "F7",
        stop_hk: str = "Escape",
        emergency_hk: str = "Ctrl+Shift+Escape",
    ) -> bool:
        """Starts global hotkey listener with the configured shortcuts."""
        self.stop_listening()

        if not HAS_PYNPUT:
            self.last_registration_error = "pynput is not available in this environment."
            logger.warning(self.last_registration_error)
            return False

        # Check for duplicates
        shortcuts = [start_hk.lower(), pause_hk.lower(), stop_hk.lower(), emergency_hk.lower()]
        if len(set(shortcuts)) < len(shortcuts):
            self.last_registration_error = "Duplicate hotkey assignments detected. Please assign unique keys."
            logger.warning(self.last_registration_error)
            return False

        hotkeys_dict = {}

        try:
            if self.on_start and start_hk:
                hotkeys_dict[normalize_hotkey_format(start_hk)] = self.on_start

            if self.on_toggle_pause and pause_hk:
                hotkeys_dict[normalize_hotkey_format(pause_hk)] = self.on_toggle_pause

            if self.on_stop and stop_hk:
                hotkeys_dict[normalize_hotkey_format(stop_hk)] = self.on_stop

            if self.on_emergency_stop and emergency_hk:
                hotkeys_dict[normalize_hotkey_format(emergency_hk)] = self.on_emergency_stop

            self._hotkey_listener = keyboard.GlobalHotKeys(hotkeys_dict)
            self._hotkey_listener.daemon = True
            self._hotkey_listener.start()
            self._is_active = True
            self.last_registration_error = None
            logger.info("Global hotkeys successfully registered: %s", hotkeys_dict.keys())
            return True

        except Exception as exc:
            self.last_registration_error = f"Failed to register global hotkeys: {exc}"
            logger.error(self.last_registration_error)
            self._is_active = False
            return False

    def stop_listening(self):
        """Stops the global hotkey listener thread."""
        if self._hotkey_listener:
            try:
                self._hotkey_listener.stop()
            except Exception as e:
                logger.debug("Error stopping hotkey listener: %s", e)
            self._hotkey_listener = None
        self._is_active = False

    def is_active(self) -> bool:
        return self._is_active
