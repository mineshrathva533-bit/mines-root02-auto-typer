"""
Typing Engine for mines.root02.
Implements the 7-state thread-safe state machine:
IDLE -> COUNTDOWN -> TYPING -> PAUSED -> STOPPING -> COMPLETED -> ERROR

Supports 5 distinct typing modes with high-precision Windows timing:
1. Mode A: Exact Paste Mode (100% exact multi-paragraph and binary clipboard preservation)
2. Mode B: Human-Paced Mode (configurable WPM 10-300 via 12/WPM formula, micro-variance, natural pauses, optional typo simulation)
3. Mode C: Fixed-Interval Mode (fixed ms interval with live WPM/CPS calculations)
4. Mode D: Fast Sequential Mode (characters-per-second slider 10-200 CPS)
5. Mode E: Macro Mode (extended tokens: {ENTER}, {TAB}, {SPACE}, {BACKSPACE}, {DELAY}, {CTRL+A}, {CTRL+C}, {CTRL+V}, {REPEAT}, {RANDOM}, {DATE}, {TIME}, {CLIPBOARD} with speed multiplier)

Exact text preservation: preserves every character, newline, blank line, space, tab,
and Unicode/Gujarati text without altering whitespace.
"""

from dataclasses import dataclass, field
from enum import Enum
import logging
import random
import sys
import threading
import time
from typing import Callable, Optional, Dict, Any, List

from app.clipboard_manager import ClipboardManager
from app.editor import count_words, count_lines
from app.macro_parser import parse_macro, ActionType, MacroAction, MacroParseError

logger = logging.getLogger("mines.root02.Engine")


# QWERTY adjacent key map for typo simulation
QWERTY_NEIGHBORS: Dict[str, str] = {
    'a': 's', 'b': 'v', 'c': 'x', 'd': 'f', 'e': 'r', 'f': 'g', 'g': 'h',
    'h': 'j', 'i': 'o', 'j': 'k', 'k': 'l', 'l': 'k', 'm': 'n', 'n': 'm',
    'o': 'p', 'p': 'o', 'q': 'w', 'r': 't', 's': 'd', 't': 'y', 'u': 'i',
    'v': 'b', 'w': 'e', 'x': 'c', 'y': 'u', 'z': 'x',
    'A': 'S', 'B': 'V', 'C': 'X', 'D': 'F', 'E': 'R', 'F': 'G', 'G': 'H',
    'H': 'J', 'I': 'O', 'J': 'K', 'K': 'L', 'L': 'K', 'M': 'N', 'N': 'M',
    'O': 'P', 'P': 'O', 'Q': 'W', 'R': 'T', 'S': 'D', 'T': 'Y', 'U': 'I',
    'V': 'B', 'W': 'E', 'X': 'C', 'Y': 'U', 'Z': 'X',
}


def is_app_foreground(app_pid: Optional[int]) -> bool:
    """Returns True if the current foreground window belongs to app_pid on Windows."""
    if not app_pid or not sys.platform.startswith("win"):
        return False
    try:
        import ctypes
        fg_hwnd = ctypes.windll.user32.GetForegroundWindow()
        if not fg_hwnd:
            return False
        pid = ctypes.c_ulong()
        ctypes.windll.user32.GetWindowThreadProcessId(fg_hwnd, ctypes.byref(pid))
        return pid.value == app_pid
    except Exception:
        return False


def wait_for_input_release(stop_event: threading.Event, max_wait_sec: float = 1.0) -> bool:
    """Waits until user releases mouse buttons and modifier keys so target caret settles."""
    if not sys.platform.startswith("win"):
        return True
    try:
        import ctypes
        end_time = time.time() + max_wait_sec
        while time.time() < end_time:
            if stop_event.is_set():
                return False
            # Check VK_LBUTTON (0x01), VK_RBUTTON (0x02), VK_CONTROL (0x11), VK_MENU/Alt (0x12)
            lbutton = bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)
            rbutton = bool(ctypes.windll.user32.GetAsyncKeyState(0x02) & 0x8000)
            ctrl = bool(ctypes.windll.user32.GetAsyncKeyState(0x11) & 0x8000)
            alt = bool(ctypes.windll.user32.GetAsyncKeyState(0x12) & 0x8000)
            if not lbutton and not rbutton and not ctrl and not alt:
                break
            time.sleep(0.02)
        return True
    except Exception:
        return True


def enable_windows_timer_resolution():
    """Sets Windows multimedia timer resolution to 1ms for sub-millisecond pacing precision."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.winmm.timeBeginPeriod(1)
        except Exception:
            pass


def disable_windows_timer_resolution():
    """Restores default Windows timer resolution."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.winmm.timeEndPeriod(1)
        except Exception:
            pass


# pynput keyboard controller
try:
    from pynput.keyboard import Controller as KeyboardController, Key
    HAS_PYNPUT = True
except ImportError:
    HAS_PYNPUT = False
    KeyboardController = None
    Key = None

# =============================================================================
# Native Win32 SendInput Structures for 16-bit Unicode Input
# =============================================================================
if sys.platform.startswith("win"):
    import ctypes
    from ctypes import wintypes

    class _KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD),
            ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD),
        ]

    class _MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ctypes.c_size_t),
        ]

    class _INPUT_UNION(ctypes.Union):
        _fields_ = [
            ("ki", _KEYBDINPUT),
            ("mi", _MOUSEINPUT),
            ("hi", _HARDWAREINPUT),
        ]

    class _INPUT(ctypes.Structure):
        _anonymous_ = ("union",)
        _fields_ = [
            ("type", wintypes.DWORD),
            ("union", _INPUT_UNION),
        ]


def send_unicode_char_windows(char: str) -> bool:
    """
    Sends a character using native Windows SendInput with KEYEVENTF_UNICODE.
    Preserves full 16-bit UTF-16 code units (wScan WORD) without 8-bit truncation.
    Guarantees 100% fidelity for Gujarati letters, conjuncts, Hindi/Indic scripts,
    currency signs (₹), and surrogate pairs (emojis / SMP).
    """
    if not sys.platform.startswith("win"):
        return False
    try:
        utf16_bytes = char.encode("utf-16-le")
        num_code_units = len(utf16_bytes) // 2
        if num_code_units == 0:
            return True

        KEYEVENTF_UNICODE = 0x0004
        KEYEVENTF_KEYUP = 0x0002
        INPUT_KEYBOARD = 1

        total_inputs = num_code_units * 2
        input_array = (_INPUT * total_inputs)()

        idx = 0
        for i in range(0, len(utf16_bytes), 2):
            code_unit = int.from_bytes(utf16_bytes[i : i + 2], byteorder="little")

            # KeyDown
            input_array[idx].type = INPUT_KEYBOARD
            input_array[idx].ki.wVk = 0
            input_array[idx].ki.wScan = code_unit
            input_array[idx].ki.dwFlags = KEYEVENTF_UNICODE
            input_array[idx].ki.time = 0
            input_array[idx].ki.dwExtraInfo = 0
            idx += 1

            # KeyUp
            input_array[idx].type = INPUT_KEYBOARD
            input_array[idx].ki.wVk = 0
            input_array[idx].ki.wScan = code_unit
            input_array[idx].ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
            input_array[idx].ki.time = 0
            input_array[idx].ki.dwExtraInfo = 0
            idx += 1

        sent = ctypes.windll.user32.SendInput(
            total_inputs, input_array, ctypes.sizeof(_INPUT)
        )
        return sent == total_inputs
    except Exception as e:
        logger.debug("send_unicode_char_windows error for %r: %s", char, e)
        return False


class TypingState(str, Enum):
    IDLE = "IDLE"
    COUNTDOWN = "COUNTDOWN"
    TYPING = "TYPING"
    PAUSED = "PAUSED"
    STOPPING = "STOPPING"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


class TypingMode(str, Enum):
    EXACT_PASTE = "paste"
    HUMAN_PACED = "human"
    HUMAN_LIKE = "human"  # Backwards compatibility alias
    FIXED_INTERVAL = "fixed"
    FAST = "fast"
    MACRO = "macro"


@dataclass
class EngineConfig:
    mode: TypingMode = TypingMode.EXACT_PASTE

    # Human-Paced Mode
    wpm: int = 65  # 10 to 300 WPM
    human_variance_percent: int = 25  # 0 to 50%
    variance_percent: Optional[int] = None
    min_delay_ms: int = 15
    max_delay_ms: int = 85
    punctuation_pause_ms: int = 220
    paragraph_pause_ms: int = 450
    enable_punctuation_pause: bool = True
    enable_paragraph_pause: bool = True
    typo_simulation_enabled: bool = False
    typo_rate_percent: int = 2

    # Fixed-Interval Mode
    fixed_delay_ms: int = 40

    # Fast Mode
    fast_cps: int = 50
    fast_delay_ms: int = 5

    # Macro Mode
    macro_speed_multiplier: float = 1.0

    # Exact Paste Mode
    paste_wait_before_ms: int = 50
    paste_wait_after_ms: int = 300
    restore_clipboard: bool = True

    # General Workflow
    countdown_seconds: int = 3
    repeat_count: int = 1
    repeat_delay_sec: float = 1.0
    wait_for_target_focus: bool = False
    app_pid: Optional[int] = None

    def __post_init__(self):
        if self.variance_percent is not None:
            self.human_variance_percent = self.variance_percent
        elif self.human_variance_percent is not None:
            self.variance_percent = self.human_variance_percent


class TypingEngine:
    """
    Thread-safe typing engine with state machine, progress tracking,
    exact text preservation, and dynamic speed adjustment.
    """

    def __init__(
        self,
        on_state_change: Optional[Callable[[TypingState, str], None]] = None,
        on_progress: Optional[Callable[[int, int, float, float], None]] = None,
        on_finished: Optional[Callable[..., None]] = None,
        on_speed_change: Optional[Callable[[int, str], None]] = None,
    ):
        self.on_state_change = on_state_change
        self.on_progress = on_progress
        self.on_finished = on_finished
        self.on_speed_change = on_speed_change

        self._lock = threading.RLock()
        self._state: TypingState = TypingState.IDLE

        # Threading signals
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._worker_thread: Optional[threading.Thread] = None
        self._active_config: Optional[EngineConfig] = None

        # Tracking metrics
        self.total_chars: int = 0
        self.completed_chars: int = 0
        self.current_char_index: int = 0
        self.current_action_index: int = 0
        self.start_time: float = 0.0
        self.elapsed_time: float = 0.0
        self.last_error: str = ""
        self.current_repeat: int = 1

        # Keyboard & Clipboard controllers
        if HAS_PYNPUT:
            self._keyboard = KeyboardController()
        else:
            self._keyboard = None
        self._clipboard = ClipboardManager()

    @property
    def state(self) -> TypingState:
        with self._lock:
            if self._state == TypingState.STOPPING and not (self._worker_thread and self._worker_thread.is_alive()):
                self._state = TypingState.IDLE
            return self._state

    @state.setter
    def state(self, value: TypingState):
        with self._lock:
            self._state = value

    def set_state(self, new_state: TypingState, message: str = ""):
        with self._lock:
            self.state = new_state
        if self.on_state_change:
            self.on_state_change(new_state, message)

    def is_running(self) -> bool:
        with self._lock:
            thread_alive = bool(self._worker_thread and self._worker_thread.is_alive())
            if not thread_alive and self.state == TypingState.STOPPING:
                self.state = TypingState.IDLE
            return thread_alive and self.state in (
                TypingState.COUNTDOWN,
                TypingState.TYPING,
                TypingState.PAUSED,
                TypingState.STOPPING,
            )

    def reset(self):
        """Resets engine state to IDLE if not running."""
        with self._lock:
            if not self.is_running():
                self._stop_event.clear()
                self._pause_event.clear()
                self.current_char_index = 0
                self.current_action_index = 0
                self.completed_chars = 0
                self.total_chars = 0
                self.elapsed_time = 0.0
                self.last_error = ""
                self.current_repeat = 1
                self.set_state(TypingState.IDLE, "Ready")

    def speed_up(self, delta_wpm: int = 5):
        """Dynamically increases typing speed while running."""
        with self._lock:
            if self._active_config:
                self._active_config.wpm = min(300, self._active_config.wpm + delta_wpm)
                msg = f"Speed increased to {self._active_config.wpm} WPM (+{delta_wpm})"
                logger.info(msg)
                if self.on_speed_change:
                    self.on_speed_change(self._active_config.wpm, msg)

    def speed_down(self, delta_wpm: int = 5):
        """Dynamically decreases typing speed while running."""
        with self._lock:
            if self._active_config:
                self._active_config.wpm = max(10, self._active_config.wpm - delta_wpm)
                msg = f"Speed decreased to {self._active_config.wpm} WPM (-{delta_wpm})"
                logger.info(msg)
                if self.on_speed_change:
                    self.on_speed_change(self._active_config.wpm, msg)

    def start(self, text: str, config: EngineConfig):
        """Starts a new typing job in a background thread."""
        with self._lock:
            # If previous worker thread is alive, safely terminate if stopping/paused/completed
            if self._worker_thread and self._worker_thread.is_alive():
                if self.state in (TypingState.STOPPING, TypingState.PAUSED) or self._stop_event.is_set():
                    self._stop_event.set()
                    self._pause_event.clear()
                self._worker_thread.join(timeout=1.0)
                if self._worker_thread.is_alive() and self.state == TypingState.TYPING:
                    logger.warning("Typing job already running.")
                    return
            elif self.is_running():
                if self.state == TypingState.PAUSED:
                    self._stop_event.set()
                    self._pause_event.clear()
                else:
                    logger.warning("Typing job already running.")
                    return

            self._stop_event.clear()
            self._pause_event.clear()
            self._active_config = config
            self.total_chars = len(text)
            self.completed_chars = 0
            self.current_char_index = 0
            self.current_action_index = 0
            self.elapsed_time = 0.0
            self.last_error = ""
            self.current_repeat = 1

            initial_state = TypingState.COUNTDOWN if config.countdown_seconds > 0 else TypingState.TYPING
            self.set_state(
                initial_state,
                f"Starting in {config.countdown_seconds}s..." if config.countdown_seconds > 0 else "Typing in progress..."
            )

            self._worker_thread = threading.Thread(
                target=self._run_job,
                args=(text, config),
                daemon=True,
                name="MinesRoot02Worker"
            )
            self._worker_thread.start()

    def pause(self):
        """Pauses the current typing job without losing progress."""
        with self._lock:
            if self.state == TypingState.TYPING:
                self._pause_event.set()
                self.set_state(TypingState.PAUSED, "Typing paused.")

    def resume(self):
        """Resumes a paused typing job."""
        with self._lock:
            if self.state == TypingState.PAUSED:
                self._pause_event.clear()
                self.set_state(TypingState.TYPING, "Resuming typing...")

    def toggle_pause(self):
        """Toggles between pause and resume."""
        with self._lock:
            if self.state == TypingState.TYPING:
                self.pause()
            elif self.state == TypingState.PAUSED:
                self.resume()

    def stop(self, is_emergency: bool = False):
        """Stops the typing job immediately."""
        with self._lock:
            thread_alive = bool(self._worker_thread and self._worker_thread.is_alive())
            if not thread_alive or self._state in (TypingState.IDLE, TypingState.COMPLETED):
                self._stop_event.clear()
                self._pause_event.clear()
                self.set_state(TypingState.IDLE, "Idle")
                return

            msg = "Emergency stop triggered!" if is_emergency else "Stopping typing..."
            self._stop_event.set()
            self._pause_event.clear()  # Unblock paused thread
            self.set_state(TypingState.STOPPING, msg)
            self._release_all_modifiers()

        if self._worker_thread and self._worker_thread.is_alive() and threading.current_thread() != self._worker_thread:
            self._worker_thread.join(timeout=1.5)
            with self._lock:
                if not self._worker_thread.is_alive():
                    self.set_state(TypingState.IDLE, "Typing stopped.")

    def _sleep_interruptible(self, seconds: float) -> bool:
        """
        Sleeps for the given duration with high precision while checking stop and pause signals.
        Returns False if stopped, True if slept completely.
        """
        if seconds <= 0:
            return not self._stop_event.is_set()

        end_time = time.perf_counter() + seconds
        while time.perf_counter() < end_time:
            if self._stop_event.is_set():
                return False

            while self._pause_event.is_set():
                if self._stop_event.is_set():
                    return False
                time.sleep(0.04)

            remaining = end_time - time.perf_counter()
            if remaining <= 0:
                break
            if remaining > 0.015:
                time.sleep(min(0.02, remaining - 0.005))
            else:
                # Busy-wait for high-precision sub-15ms resolution on Windows
                pass

        return not self._stop_event.is_set()

    def _release_all_modifiers(self):
        """Ensures modifier keys (Ctrl, Shift, Alt, Win) are safely released after stops or errors."""
        if HAS_PYNPUT and self._keyboard:
            try:
                self._keyboard.release(Key.ctrl)
                self._keyboard.release(Key.shift)
                self._keyboard.release(Key.alt)
                self._keyboard.release(Key.cmd)
            except Exception:
                pass

        if sys.platform.startswith("win"):
            try:
                import ctypes
                user32 = ctypes.windll.user32
                KEYEVENTF_KEYUP = 0x0002
                # Release VK_CONTROL (0x11), VK_SHIFT (0x10), VK_MENU/Alt (0x12), VK_LWIN (0x5B), VK_RWIN (0x5C)
                for vk in (0x10, 0x11, 0x12, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5):
                    user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)
            except Exception as e:
                logger.debug("Failed releasing Win32 modifiers: %s", e)

    def _notify_progress(self, current: int, total: int, elapsed: float, est_rem: float = 0.0):
        if self.on_progress:
            self.on_progress(current, total, elapsed, est_rem)

    def _run_job(self, text: str, config: EngineConfig):
        """Background worker thread executing the countdown, repeat loop, and typing engine."""
        enable_windows_timer_resolution()
        try:
            total_repeats = max(1, config.repeat_count)

            for rep_idx in range(total_repeats):
                self.current_repeat = rep_idx + 1

                # 1. Countdown phase (executed on first iteration or countdown requested)
                if rep_idx == 0 and config.countdown_seconds > 0:
                    for remaining in range(config.countdown_seconds, 0, -1):
                        self.set_state(TypingState.COUNTDOWN, f"Switch to target application! Starting in {remaining}s...")
                        if not self._sleep_interruptible(1.0):
                            self.set_state(TypingState.IDLE, "Typing cancelled during countdown.")
                            return
                elif rep_idx > 0:
                    # Delay between repeats
                    self.set_state(TypingState.COUNTDOWN, f"Repeat {self.current_repeat}/{total_repeats}: starting in {config.repeat_delay_sec:.1f}s...")
                    if not self._sleep_interruptible(config.repeat_delay_sec):
                        self.set_state(TypingState.IDLE, "Repeat sequence stopped.")
                        return

                if self._stop_event.is_set():
                    self.set_state(TypingState.IDLE, "Stopped before typing.")
                    return

                # 2. Target window focus check: ensure we do not type into mines.root02 itself
                if config.wait_for_target_focus and config.app_pid:
                    max_focus_wait = 30.0
                    focus_start = time.time()
                    while is_app_foreground(config.app_pid) and (time.time() - focus_start < max_focus_wait):
                        self.set_state(
                            TypingState.COUNTDOWN,
                            "Ready! Click inside target application to position cursor and start typing..."
                        )
                        if not self._sleep_interruptible(0.05):
                            self.set_state(TypingState.IDLE, "Typing cancelled before target focus.")
                            return

                    if is_app_foreground(config.app_pid):
                        self.set_state(TypingState.IDLE, "Typing cancelled: target application was not focused.")
                        return

                # 3. Input settling: wait for mouse button and modifier keys to release
                if not wait_for_input_release(self._stop_event, max_wait_sec=0.8):
                    self.set_state(TypingState.IDLE, "Typing cancelled.")
                    return

                # Release simulated modifier keys and allow target caret to settle
                self._release_all_modifiers()
                if config.wait_for_target_focus:
                    if not self._sleep_interruptible(0.12):
                        self.set_state(TypingState.IDLE, "Typing cancelled.")
                        return

                if self._stop_event.is_set():
                    self.set_state(TypingState.IDLE, "Stopped before typing.")
                    return

                repeat_info = f" (Pass {self.current_repeat}/{total_repeats})" if total_repeats > 1 else ""
                self.set_state(TypingState.TYPING, f"Typing in progress{repeat_info}...")
                self.start_time = time.time()
                self.current_char_index = 0
                self.completed_chars = 0

                # Execute selected mode
                if config.mode == TypingMode.EXACT_PASTE:
                    self._execute_paste_mode(text, config)
                elif config.mode == TypingMode.FIXED_INTERVAL:
                    self._execute_fixed_mode(text, config)
                elif config.mode == TypingMode.FAST:
                    self._execute_fast_mode(text, config)
                elif config.mode == TypingMode.MACRO:
                    self._execute_macro_mode(text, config)
                else:  # HUMAN_PACED default
                    self._execute_human_mode(text, config)

                if self._stop_event.is_set():
                    self.set_state(TypingState.IDLE, "Typing stopped by user.")
                    return

            self.completed_chars = self.total_chars
            self.current_char_index = self.total_chars
            self.elapsed_time = time.time() - self.start_time
            self._notify_progress(self.total_chars, self.total_chars, self.elapsed_time, est_rem=0.0)
            self.set_state(TypingState.COMPLETED, f"Typing completed! {self.total_chars} characters processed.")
            if self.on_finished:
                words = count_words(text)
                lines = count_lines(text)
                try:
                    self.on_finished(self.completed_chars, words, lines, self.elapsed_time)
                except TypeError:
                    self.on_finished(self.completed_chars, self.elapsed_time)

        except MacroParseError as mpe:
            self.last_error = str(mpe)
            logger.error("Macro parse error: %s", mpe)
            self.set_state(TypingState.ERROR, f"Macro Error: {mpe}")
        except Exception as exc:
            self.last_error = str(exc)
            logger.exception("Unexpected error in typing engine: %s", exc)
            self.set_state(TypingState.ERROR, f"Error: {exc}")
        finally:
            disable_windows_timer_resolution()
            self._release_all_modifiers()
            if self.state == TypingState.STOPPING or self._stop_event.is_set():
                if self.state != TypingState.COMPLETED:
                    self.set_state(TypingState.IDLE, "Typing stopped by user.")

    def _type_char(self, char: str):
        """
        Types a single character or simulates Enter/Tab without altering whitespace.
        Supports UTF-8, Gujarati, Hindi, symbols (₹), and emojis directly with
        Windows SendInput KEYEVENTF_UNICODE preserving full 16-bit code units.
        """
        try:
            if char in ("\n", "\r"):
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.enter)
                    self._keyboard.release(Key.enter)
                return
            elif char == "\t":
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.tab)
                    self._keyboard.release(Key.tab)
                return

            # Native Windows SendInput with KEYEVENTF_UNICODE for non-ASCII or all Unicode
            if sys.platform.startswith("win") and ord(char) > 127:
                if send_unicode_char_windows(char):
                    return

            # Standard ASCII typing via pynput
            if HAS_PYNPUT and self._keyboard:
                self._keyboard.type(char)
        except Exception as e:
            logger.debug("Failed typing character %r: %s", char, e)

    def _execute_paste_mode(self, text: str, config: EngineConfig):
        """
        Exact Paste Mode: recommended mode for 100% faithful text reproduction.
        Preserves all multiple paragraphs, blank lines, spaces, tabs, and Unicode characters.
        Uses configurable pre-paste and post-paste clipboard restoration delay.
        """
        self.current_char_index = 0
        # 1. Backup current clipboard safely
        if config.restore_clipboard:
            self._clipboard.backup_clipboard()

        # 2. Put exact text on clipboard
        self._clipboard.set_text(text)
        pre_delay = max(0.02, config.paste_wait_before_ms / 1000.0)
        if not self._sleep_interruptible(pre_delay):
            if config.restore_clipboard:
                self._clipboard.restore_clipboard(delay_seconds=0.0)
            return

        # 3. Simulate Ctrl+V (paste)
        if HAS_PYNPUT and self._keyboard:
            self._keyboard.press(Key.ctrl)
            self._keyboard.press('v')
            self._keyboard.release('v')
            self._keyboard.release(Key.ctrl)

        self.current_char_index = len(text)
        self.completed_chars = len(text)
        self.elapsed_time = time.time() - self.start_time
        self._notify_progress(self.completed_chars, self.total_chars, self.elapsed_time, est_rem=0.0)

        # 4. Safely restore previous clipboard after the configured post-paste delay
        if config.restore_clipboard:
            post_delay = max(0.1, config.paste_wait_after_ms / 1000.0)
            self._clipboard.restore_clipboard(delay_seconds=post_delay)

    def _execute_human_mode(self, text: str, config: EngineConfig):
        """
        Human-Paced Mode: configurable typing pace with micro-delay variation,
        formula: delay = 12 / WPM, natural punctuation pauses, paragraph pauses,
        and optional typo simulation. Never alters original text sequence.
        """
        # Base delay formula: 12 seconds / WPM (e.g. 60 WPM = 0.200s per char)
        wpm = max(10, min(300, config.wpm))
        base_delay_sec = 12.0 / float(wpm)
        var_ratio = max(0.0, min(0.5, config.human_variance_percent / 100.0))

        if config.min_delay_ms is not None and config.max_delay_ms is not None and (config.min_delay_ms != 15 or config.max_delay_ms != 85):
            min_d = max(0.001, config.min_delay_ms / 1000.0)
            max_d = max(min_d, config.max_delay_ms / 1000.0)
        else:
            min_d = max(0.005, base_delay_sec * (1.0 - var_ratio))
            max_d = max(min_d, base_delay_sec * (1.0 + var_ratio))
        punct_pause = config.punctuation_pause_ms / 1000.0
        para_pause = config.paragraph_pause_ms / 1000.0

        typo_enabled = config.typo_simulation_enabled
        typo_prob = (config.typo_rate_percent / 100.0) if typo_enabled else 0.0

        n = len(text)
        while self.current_char_index < n:
            if not self._sleep_interruptible(0.001):
                break

            char = text[self.current_char_index]
            is_newline = False

            # Normalize CRLF pairs: handle '\r\n' strictly as a single Enter action
            if char == '\r' and self.current_char_index + 1 < n and text[self.current_char_index + 1] == '\n':
                self._type_char('\n')
                self.current_char_index += 1  # Skip the '\n' of the pair
                self.completed_chars += 2
                is_newline = True
            elif char in ('\n', '\r'):
                self._type_char('\n')
                self.completed_chars += 1
                is_newline = True
            else:
                # Optional typo simulation for ASCII alphabetic characters
                if typo_enabled and char in QWERTY_NEIGHBORS and random.random() < typo_prob:
                    wrong_char = QWERTY_NEIGHBORS[char]
                    self._type_char(wrong_char)
                    # Noticeable pause realizing the typo
                    self._sleep_interruptible(random.uniform(0.12, 0.22))
                    # Press backspace to correct it
                    if HAS_PYNPUT and self._keyboard:
                        self._keyboard.press(Key.backspace)
                        self._keyboard.release(Key.backspace)
                    self._sleep_interruptible(random.uniform(0.06, 0.12))

                self._type_char(char)
                self.completed_chars += 1

            self.elapsed_time = time.time() - self.start_time

            # Recalculate dynamic delay in case WPM changed via hotkey (Ctrl+Up / Ctrl+Down)
            cur_wpm = max(10, min(300, config.wpm))
            cur_base_sec = 12.0 / float(cur_wpm)
            cur_min_d = max(0.005, cur_base_sec * (1.0 - var_ratio))
            cur_max_d = max(cur_min_d, cur_base_sec * (1.0 + var_ratio))

            if self.completed_chars > 0:
                rate = self.completed_chars / max(0.01, self.elapsed_time)
                rem_chars = max(0, self.total_chars - self.completed_chars)
                est_rem = rem_chars / rate
            else:
                est_rem = 0.0

            if self.completed_chars % 2 == 0 or self.completed_chars >= self.total_chars:
                self._notify_progress(min(self.completed_chars, self.total_chars), self.total_chars, self.elapsed_time, est_rem)

            # Determine pacing delay
            if config.enable_paragraph_pause and is_newline and self.current_char_index + 1 < n and text[self.current_char_index + 1] in ('\n', '\r'):
                delay = para_pause
            elif config.enable_punctuation_pause and char in ".,!?;:":
                delay = punct_pause + random.uniform(-0.02, 0.04)
            elif char == ' ':
                delay = cur_min_d + (cur_max_d - cur_min_d) * 0.6 + random.uniform(0.0, 0.02)
            else:
                delay = random.uniform(cur_min_d, cur_max_d)

            if not self._sleep_interruptible(max(0.005, delay)):
                break

            self.current_char_index += 1

    def _execute_fixed_mode(self, text: str, config: EngineConfig):
        """
        Fixed-Interval Mode: predictable typing pace with constant delay between inputs.
        CRLF pairs treated as single enter action.
        """
        delay = max(0.005, config.fixed_delay_ms / 1000.0)
        n = len(text)

        while self.current_char_index < n:
            if not self._sleep_interruptible(0.001):
                break

            char = text[self.current_char_index]
            if char == '\r' and self.current_char_index + 1 < n and text[self.current_char_index + 1] == '\n':
                self._type_char('\n')
                self.current_char_index += 1
                self.completed_chars += 2
            elif char in ('\n', '\r'):
                self._type_char('\n')
                self.completed_chars += 1
            else:
                self._type_char(char)
                self.completed_chars += 1

            self.elapsed_time = time.time() - self.start_time
            rem_chars = max(0, self.total_chars - self.completed_chars)
            est_rem = rem_chars * delay

            if self.completed_chars % 4 == 0 or self.completed_chars >= self.total_chars:
                self._notify_progress(min(self.completed_chars, self.total_chars), self.total_chars, self.elapsed_time, est_rem)

            if not self._sleep_interruptible(delay):
                break

            self.current_char_index += 1

    def _execute_fast_mode(self, text: str, config: EngineConfig):
        """
        Fast Sequential Mode: sequential input with high characters-per-second rate.
        Delay derived from fast_cps: delay = 1.0 / fast_cps, or respects fast_delay_ms if provided.
        """
        if config.fast_delay_ms is not None and config.fast_delay_ms > 0 and config.fast_delay_ms != 5:
            delay = max(0.001, config.fast_delay_ms / 1000.0)
        elif config.fast_cps and config.fast_cps > 0:
            cps = max(10, min(200, config.fast_cps))
            delay = max(0.001, 1.0 / float(cps))
        else:
            delay = max(0.001, config.fast_delay_ms / 1000.0)
        n = len(text)

        while self.current_char_index < n:
            if not self._sleep_interruptible(0.001):
                break

            char = text[self.current_char_index]
            if char == '\r' and self.current_char_index + 1 < n and text[self.current_char_index + 1] == '\n':
                self._type_char('\n')
                self.current_char_index += 1
                self.completed_chars += 2
            elif char in ('\n', '\r'):
                self._type_char('\n')
                self.completed_chars += 1
            else:
                self._type_char(char)
                self.completed_chars += 1

            self.elapsed_time = time.time() - self.start_time
            rem_chars = max(0, self.total_chars - self.completed_chars)
            est_rem = rem_chars * delay

            if self.completed_chars % 8 == 0 or self.completed_chars >= self.total_chars:
                self._notify_progress(min(self.completed_chars, self.total_chars), self.total_chars, self.elapsed_time, est_rem)

            if not self._sleep_interruptible(delay):
                break

            self.current_char_index += 1

    def _execute_macro_mode(self, text: str, config: EngineConfig):
        """
        Macro Mode: parses and executes extended macro actions:
        {ENTER}, {TAB}, {SPACE}, {BACKSPACE}, {DELAY <ms>}, {CTRL+A}, {CTRL+C}, {CTRL+V},
        {REPEAT n}, {RANDOM min-max}, {DATE}, {TIME}, {CLIPBOARD}.
        Applies macro_speed_multiplier (0.25x to 4x) to character delays and pause steps.
        """
        actions = parse_macro(text)
        multiplier = max(0.1, config.macro_speed_multiplier)
        char_delay = (config.fast_delay_ms / 1000.0) / multiplier

        while self.current_action_index < len(actions):
            if not self._sleep_interruptible(0.001):
                break

            action = actions[self.current_action_index]

            if action.action_type == ActionType.TEXT:
                j = 0
                val = action.value
                val_len = len(val)
                while j < val_len:
                    if not self._sleep_interruptible(0.001):
                        break
                    char = val[j]
                    if char == '\r' and j + 1 < val_len and val[j + 1] == '\n':
                        self._type_char('\n')
                        j += 1
                        self.completed_chars += 2
                    elif char in ('\n', '\r'):
                        self._type_char('\n')
                        self.completed_chars += 1
                    else:
                        self._type_char(char)
                        self.completed_chars += 1
                    self.elapsed_time = time.time() - self.start_time
                    self._sleep_interruptible(char_delay)
                    j += 1

            elif action.action_type == ActionType.KEY_ENTER:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.enter)
                    self._keyboard.release(Key.enter)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.02 / multiplier)

            elif action.action_type == ActionType.KEY_TAB:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.tab)
                    self._keyboard.release(Key.tab)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.02 / multiplier)

            elif action.action_type == ActionType.KEY_SPACE:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.space)
                    self._keyboard.release(Key.space)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.02 / multiplier)

            elif action.action_type == ActionType.KEY_BACKSPACE:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.backspace)
                    self._keyboard.release(Key.backspace)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.02 / multiplier)

            elif action.action_type == ActionType.KEY_CTRL_A:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.ctrl)
                    self._keyboard.press('a')
                    self._keyboard.release('a')
                    self._keyboard.release(Key.ctrl)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.03 / multiplier)

            elif action.action_type == ActionType.KEY_CTRL_C:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.ctrl)
                    self._keyboard.press('c')
                    self._keyboard.release('c')
                    self._keyboard.release(Key.ctrl)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.03 / multiplier)

            elif action.action_type == ActionType.KEY_CTRL_V:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.ctrl)
                    self._keyboard.press('v')
                    self._keyboard.release('v')
                    self._keyboard.release(Key.ctrl)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.05 / multiplier)

            elif action.action_type == ActionType.CLIPBOARD_PASTE:
                clip_text = self._clipboard.get_text()
                if clip_text:
                    for char in clip_text:
                        self._type_char(char)
                        self._sleep_interruptible(char_delay)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1

            elif action.action_type == ActionType.DELAY:
                delay_sec = (action.delay_ms / 1000.0) / multiplier
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(delay_sec)

            elif action.action_type == ActionType.DELAY_RANDOM:
                min_sec = (action.delay_ms / 1000.0) / multiplier
                max_sec = (action.max_delay_ms / 1000.0) / multiplier
                rand_delay = random.uniform(min_sec, max_sec)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(rand_delay)

            self.elapsed_time = time.time() - self.start_time
            self._notify_progress(min(self.completed_chars, self.total_chars), self.total_chars, self.elapsed_time)

            self.current_action_index += 1
