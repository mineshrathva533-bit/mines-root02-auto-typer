"""
Typing Engine for Mines.Root02.
Implements the 7-state thread-safe state machine:
IDLE -> COUNTDOWN -> TYPING -> PAUSED -> STOPPING -> COMPLETED -> ERROR

Supports 5 distinct typing modes:
1. Mode A: Exact Paste Mode (recommended for exact multi-paragraph preservation)
2. Mode B: Human-Paced Mode (configurable speed, micro-variance, natural pauses)
3. Mode C: Fixed-Interval Mode (fixed predictable interval between keys)
4. Mode D: Fast Mode (sequential high speed)
5. Mode E: Macro Mode (interprets {ENTER}, {TAB}, {SPACE}, {BACKSPACE}, {DELAY <ms>})

Exact text preservation: preserves every character, newline, blank line, space, tab,
and Unicode/Gujarati text without altering whitespace.
"""

from dataclasses import dataclass
from enum import Enum
import logging
import random
import sys
import threading
import time
from typing import Callable, Optional

from app.clipboard_manager import ClipboardManager
from app.editor import count_words, count_lines
from app.macro_parser import parse_macro, ActionType, MacroAction, MacroParseError

logger = logging.getLogger("Mines.Root02.Engine")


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

# pynput keyboard controller
try:
    from pynput.keyboard import Controller as KeyboardController, Key
    HAS_PYNPUT = True
except ImportError:
    HAS_PYNPUT = False
    KeyboardController = None
    Key = None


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
    wpm: int = 65
    min_delay_ms: int = 15
    max_delay_ms: int = 85
    fixed_delay_ms: int = 40
    fast_delay_ms: int = 5
    punctuation_pause_ms: int = 220
    paragraph_pause_ms: int = 450
    enable_punctuation_pause: bool = True
    enable_paragraph_pause: bool = True
    countdown_seconds: int = 3
    restore_clipboard: bool = True
    wait_for_target_focus: bool = False
    app_pid: Optional[int] = None


class TypingEngine:
    """
    Thread-safe typing engine with state machine, progress tracking,
    and exact text preservation.
    """

    def __init__(
        self,
        on_state_change: Optional[Callable[[TypingState, str], None]] = None,
        on_progress: Optional[Callable[[int, int, float, float], None]] = None,
        on_finished: Optional[Callable[[int, float], None]] = None,
    ):
        self.on_state_change = on_state_change
        self.on_progress = on_progress
        self.on_finished = on_finished

        self.state: TypingState = TypingState.IDLE
        self._lock = threading.RLock()

        # Threading signals
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._worker_thread: Optional[threading.Thread] = None

        # Tracking metrics
        self.total_chars: int = 0
        self.completed_chars: int = 0
        self.current_char_index: int = 0
        self.current_action_index: int = 0
        self.start_time: float = 0.0
        self.elapsed_time: float = 0.0
        self.last_error: str = ""

        # Keyboard & Clipboard controllers
        if HAS_PYNPUT:
            self._keyboard = KeyboardController()
        else:
            self._keyboard = None
        self._clipboard = ClipboardManager()

    def set_state(self, new_state: TypingState, message: str = ""):
        with self._lock:
            self.state = new_state
        if self.on_state_change:
            self.on_state_change(new_state, message)

    def is_running(self) -> bool:
        with self._lock:
            thread_alive = bool(self._worker_thread and self._worker_thread.is_alive())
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
                self.set_state(TypingState.IDLE, "Ready")

    def start(self, text: str, config: EngineConfig):
        """Starts a new typing job in a background thread."""
        with self._lock:
            # If previous worker thread is alive, safely terminate if stopping/paused/completed
            if self._worker_thread and self._worker_thread.is_alive():
                if self.state in (TypingState.STOPPING, TypingState.PAUSED, TypingState.COMPLETED) or self._stop_event.is_set():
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
            self.total_chars = len(text)
            self.completed_chars = 0
            self.current_char_index = 0
            self.current_action_index = 0
            self.elapsed_time = 0.0
            self.last_error = ""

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
            if not self.is_running() and not (self._worker_thread and self._worker_thread.is_alive()):
                self._stop_event.clear()
                self._pause_event.clear()
                self.set_state(TypingState.IDLE, "Idle")
                return

            msg = "Emergency stop triggered!" if is_emergency else "Stopping typing..."
            self._stop_event.set()
            self._pause_event.clear()  # Unblock paused thread
            self.set_state(TypingState.STOPPING, msg)
            self._release_all_modifiers()

    def _sleep_interruptible(self, seconds: float) -> bool:
        """
        Sleeps for the given duration in small intervals while checking stop and pause signals.
        Returns False if stopped, True if slept completely.
        """
        if seconds <= 0:
            return not self._stop_event.is_set()

        end_time = time.time() + seconds
        while time.time() < end_time:
            if self._stop_event.is_set():
                return False

            while self._pause_event.is_set():
                if self._stop_event.is_set():
                    return False
                time.sleep(0.04)

            chunk = min(0.04, end_time - time.time())
            if chunk > 0:
                time.sleep(chunk)

        return not self._stop_event.is_set()

    def _release_all_modifiers(self):
        """Ensures modifier keys (Ctrl, Shift, Alt) are safely released after stops or errors."""
        if not HAS_PYNPUT or not self._keyboard:
            return
        try:
            self._keyboard.release(Key.ctrl)
            self._keyboard.release(Key.shift)
            self._keyboard.release(Key.alt)
        except Exception as e:
            logger.debug("Failed releasing modifiers: %s", e)

    def _notify_progress(self, current: int, total: int, elapsed: float, est_rem: float = 0.0):
        if self.on_progress:
            self.on_progress(current, total, elapsed, est_rem)

    def _run_job(self, text: str, config: EngineConfig):
        """Background worker thread executing the countdown and typing engine."""
        try:
            # 1. Countdown phase
            if config.countdown_seconds > 0:
                for remaining in range(config.countdown_seconds, 0, -1):
                    self.set_state(TypingState.COUNTDOWN, f"Switch to target application! Starting in {remaining}s...")
                    if not self._sleep_interruptible(1.0):
                        self.set_state(TypingState.IDLE, "Typing cancelled during countdown.")
                        return

            if self._stop_event.is_set():
                self.set_state(TypingState.IDLE, "Stopped before typing.")
                return

            # 2. Target window focus check: ensure we do not type into Mines.Root02 itself
            if config.wait_for_target_focus and config.app_pid:
                max_focus_wait = 30.0  # Wait up to 30s for user to switch to target window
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

            self.set_state(TypingState.TYPING, "Typing in progress...")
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
            else:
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
            self._release_all_modifiers()
            if self._stop_event.is_set() and self.state != TypingState.IDLE:
                self.set_state(TypingState.IDLE, "Typing stopped by user.")

    def _type_char(self, char: str):
        """
        Types a single character or simulates Enter/Tab without altering whitespace.
        Supports UTF-8 and Gujarati characters directly.
        """
        if not HAS_PYNPUT or not self._keyboard:
            return

        try:
            if char in ("\n", "\r"):
                self._keyboard.press(Key.enter)
                self._keyboard.release(Key.enter)
            elif char == "\t":
                self._keyboard.press(Key.tab)
                self._keyboard.release(Key.tab)
            else:
                self._keyboard.type(char)
        except Exception as e:
            logger.debug("Failed typing character %r: %s", char, e)

    def _execute_paste_mode(self, text: str, config: EngineConfig):
        """
        Exact Paste Mode: recommended mode for 100% faithful text reproduction.
        Preserves all multiple paragraphs, blank lines, spaces, tabs, and Unicode characters.
        """
        self.current_char_index = 0
        # 1. Backup current clipboard
        if config.restore_clipboard:
            self._clipboard.backup_clipboard()

        # 2. Put exact text on clipboard
        self._clipboard.set_text(text)
        if not self._sleep_interruptible(0.05):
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

        # 4. Safely restore previous clipboard after a brief delay
        if config.restore_clipboard:
            self._clipboard.restore_clipboard(delay_seconds=0.2)

    def _execute_human_mode(self, text: str, config: EngineConfig):
        """
        Human-Paced Mode: configurable typing pace with micro-delay variation,
        punctuation pauses, and paragraph pauses. Never alters original text sequence.
        Always starts from current_char_index (0 for a new session).
        """
        min_d = max(0.005, config.min_delay_ms / 1000.0)
        max_d = max(min_d, config.max_delay_ms / 1000.0)
        punct_pause = config.punctuation_pause_ms / 1000.0
        para_pause = config.paragraph_pause_ms / 1000.0

        n = len(text)
        while self.current_char_index < n:
            if not self._sleep_interruptible(0.001):
                break

            char = text[self.current_char_index]
            is_newline = False

            # Handle CRLF pair as single enter action
            if char == '\r' and self.current_char_index + 1 < n and text[self.current_char_index + 1] == '\n':
                self._type_char('\n')
                self.current_char_index += 1  # Skip the \n of the CRLF pair
                self.completed_chars += 2
                is_newline = True
            elif char in ('\n', '\r'):
                self._type_char('\n')
                self.completed_chars += 1
                is_newline = True
            else:
                self._type_char(char)
                self.completed_chars += 1

            self.elapsed_time = time.time() - self.start_time

            # Calculate remaining estimate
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
                delay = min_d + (max_d - min_d) * 0.6 + random.uniform(0.0, 0.02)
            else:
                delay = random.uniform(min_d, max_d)

            if not self._sleep_interruptible(max(0.005, delay)):
                break

            self.current_char_index += 1

    def _execute_fixed_mode(self, text: str, config: EngineConfig):
        """
        Fixed-Interval Mode: predictable typing pace with constant delay between inputs.
        Always starts from current_char_index (0 for a new session).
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
        Fast Mode: sequential input with minimal delay.
        Always starts from current_char_index (0 for a new session).
        """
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
        Macro Mode: parses and executes {ENTER}, {TAB}, {SPACE}, {BACKSPACE}, {DELAY <ms>}
        while preserving all surrounding literal text exactly.
        Always starts from current_action_index (0 for a new session).
        """
        actions = parse_macro(text)

        while self.current_action_index < len(actions):
            if not self._sleep_interruptible(0.001):
                break

            action = actions[self.current_action_index]

            if action.action_type == ActionType.TEXT:
                # Type literal text chunk exactly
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
                    self._sleep_interruptible(config.fast_delay_ms / 1000.0)
                    j += 1

            elif action.action_type == ActionType.KEY_ENTER:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.enter)
                    self._keyboard.release(Key.enter)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.02)

            elif action.action_type == ActionType.KEY_TAB:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.tab)
                    self._keyboard.release(Key.tab)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.02)

            elif action.action_type == ActionType.KEY_SPACE:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.space)
                    self._keyboard.release(Key.space)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.02)

            elif action.action_type == ActionType.KEY_BACKSPACE:
                if HAS_PYNPUT and self._keyboard:
                    self._keyboard.press(Key.backspace)
                    self._keyboard.release(Key.backspace)
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(0.02)

            elif action.action_type == ActionType.DELAY:
                delay_sec = action.delay_ms / 1000.0
                self.completed_chars += len(action.raw_token) if action.raw_token else 1
                self._sleep_interruptible(delay_sec)

            self.elapsed_time = time.time() - self.start_time
            self._notify_progress(min(self.completed_chars, self.total_chars), self.total_chars, self.elapsed_time)

            self.current_action_index += 1
