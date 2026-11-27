"""
Macro Parser for mines.root02.
Supports tokens:
- {ENTER}
- {TAB}
- {SPACE}
- {BACKSPACE}
- {DELAY <ms>} (delay in milliseconds, e.g. {DELAY 500})
- {CTRL+A} (Select All)
- {CTRL+C} (Copy)
- {CTRL+V} (Paste)
- {REPEAT n} (Repeat previous action n times, e.g. {ENTER}{REPEAT 3})
- {RANDOM min-max} (Random delay in milliseconds, e.g. {RANDOM 100-500})
- {DATE} (Current date in YYYY-MM-DD)
- {TIME} (Current time in HH:MM:SS)
- {CLIPBOARD} (Current clipboard text)

Safe parsing, strict validation, zero shell execution.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import re
from typing import List, Optional

try:
    import pyperclip
    HAS_PYPERCLIP = True
except ImportError:
    HAS_PYPERCLIP = False
    pyperclip = None


class ActionType(str, Enum):
    TEXT = "TEXT"
    KEY_ENTER = "KEY_ENTER"
    KEY_TAB = "KEY_TAB"
    KEY_SPACE = "KEY_SPACE"
    KEY_BACKSPACE = "KEY_BACKSPACE"
    DELAY = "DELAY"
    KEY_CTRL_A = "KEY_CTRL_A"
    KEY_CTRL_C = "KEY_CTRL_C"
    KEY_CTRL_V = "KEY_CTRL_V"
    DELAY_RANDOM = "DELAY_RANDOM"
    CLIPBOARD_PASTE = "CLIPBOARD_PASTE"


@dataclass
class MacroAction:
    action_type: ActionType
    value: str = ""
    delay_ms: int = 0
    max_delay_ms: int = 0
    raw_token: str = ""

    def preview_description(self) -> str:
        if self.action_type == ActionType.TEXT:
            return f"Type text: \"{self.value}\" ({len(self.value)} chars)"
        elif self.action_type == ActionType.KEY_ENTER:
            return "Key: [Enter] (new line)"
        elif self.action_type == ActionType.KEY_TAB:
            return "Key: [Tab] (indent/next control)"
        elif self.action_type == ActionType.KEY_SPACE:
            return "Key: [Space]"
        elif self.action_type == ActionType.KEY_BACKSPACE:
            return "Key: [Backspace]"
        elif self.action_type == ActionType.DELAY:
            return f"Pause for {self.delay_ms} ms ({self.delay_ms / 1000.0:.2f}s)"
        elif self.action_type == ActionType.KEY_CTRL_A:
            return "Key: [Ctrl+A] (select all)"
        elif self.action_type == ActionType.KEY_CTRL_C:
            return "Key: [Ctrl+C] (copy)"
        elif self.action_type == ActionType.KEY_CTRL_V:
            return "Key: [Ctrl+V] (paste)"
        elif self.action_type == ActionType.DELAY_RANDOM:
            return f"Random Pause: {self.delay_ms} to {self.max_delay_ms} ms"
        elif self.action_type == ActionType.CLIPBOARD_PASTE:
            return "Clipboard: Insert current clipboard content"
        return "Unknown Action"


class MacroParseError(ValueError):
    def __init__(self, message: str, position: int = -1, token: str = ""):
        super().__init__(message)
        self.position = position
        self.token = token


# Token matching pattern
TOKEN_PATTERN = re.compile(r"\{([^{}]+)\}")


def parse_macro(text: str) -> List[MacroAction]:
    """
    Parses a macro text string into a list of MacroAction objects.
    Validates tokens and ensures no malformed tokens crash the application.
    """
    if not text:
        return []

    actions: List[MacroAction] = []
    last_end = 0

    for match in TOKEN_PATTERN.finditer(text):
        start, end = match.span()
        token_content = match.group(1).strip()
        raw_full = match.group(0)

        # Add any preceding literal text
        if start > last_end:
            literal_text = text[last_end:start]
            actions.append(MacroAction(action_type=ActionType.TEXT, value=literal_text))

        # Evaluate token
        upper_token = token_content.upper()

        if upper_token == "ENTER":
            actions.append(MacroAction(action_type=ActionType.KEY_ENTER, raw_token=raw_full))
        elif upper_token == "TAB":
            actions.append(MacroAction(action_type=ActionType.KEY_TAB, raw_token=raw_full))
        elif upper_token == "SPACE":
            actions.append(MacroAction(action_type=ActionType.KEY_SPACE, raw_token=raw_full))
        elif upper_token == "BACKSPACE":
            actions.append(MacroAction(action_type=ActionType.KEY_BACKSPACE, raw_token=raw_full))
        elif upper_token in ("CTRL+A", "CTRL-A"):
            actions.append(MacroAction(action_type=ActionType.KEY_CTRL_A, raw_token=raw_full))
        elif upper_token in ("CTRL+C", "CTRL-C"):
            actions.append(MacroAction(action_type=ActionType.KEY_CTRL_C, raw_token=raw_full))
        elif upper_token in ("CTRL+V", "CTRL-V"):
            actions.append(MacroAction(action_type=ActionType.KEY_CTRL_V, raw_token=raw_full))
        elif upper_token == "DATE":
            current_date = datetime.now().strftime("%Y-%m-%d")
            actions.append(MacroAction(action_type=ActionType.TEXT, value=current_date, raw_token=raw_full))
        elif upper_token == "TIME":
            current_time = datetime.now().strftime("%H:%M:%S")
            actions.append(MacroAction(action_type=ActionType.TEXT, value=current_time, raw_token=raw_full))
        elif upper_token == "CLIPBOARD":
            actions.append(MacroAction(action_type=ActionType.CLIPBOARD_PASTE, raw_token=raw_full))
        elif upper_token.startswith("REPEAT"):
            parts = token_content.split()
            if len(parts) != 2:
                raise MacroParseError(
                    f"Malformed REPEAT token '{raw_full}'. Format must be '{{REPEAT <count>}}' (e.g. '{{REPEAT 5}}').",
                    position=start,
                    token=raw_full,
                )
            try:
                count = int(parts[1])
            except ValueError:
                raise MacroParseError(
                    f"Invalid repeat count in '{raw_full}'. Count must be an integer.",
                    position=start,
                    token=raw_full,
                )
            if count <= 0:
                raise MacroParseError(
                    f"Repeat count in '{raw_full}' must be greater than 0.",
                    position=start,
                    token=raw_full,
                )
            if count > 1000:
                raise MacroParseError(
                    f"Repeat count exceeds safety threshold of 1000 in '{raw_full}'.",
                    position=start,
                    token=raw_full,
                )
            if not actions:
                raise MacroParseError(
                    f"Malformed REPEAT token '{raw_full}': no preceding action exists to repeat.",
                    position=start,
                    token=raw_full,
                )
            # Repeat the immediately preceding action (count - 1) additional times
            target_action = actions[-1]
            for _ in range(count - 1):
                # Copy action
                actions.append(MacroAction(
                    action_type=target_action.action_type,
                    value=target_action.value,
                    delay_ms=target_action.delay_ms,
                    max_delay_ms=target_action.max_delay_ms,
                    raw_token=target_action.raw_token,
                ))

        elif upper_token.startswith("RANDOM"):
            # Supports {RANDOM 100-500} or {RANDOM 100 500}
            content_args = token_content[6:].strip()
            range_match = re.match(r"^(\d+)\s*(?:-|to|\s)\s*(\d+)$", content_args, re.IGNORECASE)
            if not range_match:
                raise MacroParseError(
                    f"Malformed RANDOM token '{raw_full}'. Format must be '{{RANDOM <min>-<max>}}' (e.g. '{{RANDOM 100-500}}').",
                    position=start,
                    token=raw_full,
                )
            min_val = int(range_match.group(1))
            max_val = int(range_match.group(2))
            if min_val < 0 or max_val < 0:
                raise MacroParseError(
                    f"Negative values not allowed in '{raw_full}'.",
                    position=start,
                    token=raw_full,
                )
            if min_val > max_val:
                min_val, max_val = max_val, min_val
            if max_val > 300000:
                raise MacroParseError(
                    f"Random delay exceeds safety threshold (300,000 ms) in '{raw_full}'.",
                    position=start,
                    token=raw_full,
                )
            actions.append(MacroAction(
                action_type=ActionType.DELAY_RANDOM,
                delay_ms=min_val,
                max_delay_ms=max_val,
                raw_token=raw_full,
            ))

        elif upper_token.startswith("DELAY"):
            parts = token_content.split()
            if len(parts) != 2:
                raise MacroParseError(
                    f"Malformed DELAY token '{raw_full}'. Format must be '{{DELAY <milliseconds>}}' (e.g., '{{DELAY 500}}').",
                    position=start,
                    token=raw_full,
                )
            try:
                ms = int(parts[1])
            except ValueError:
                raise MacroParseError(
                    f"Invalid delay value in '{raw_full}'. Delay must be an integer in milliseconds.",
                    position=start,
                    token=raw_full,
                )
            if ms < 0:
                raise MacroParseError(
                    f"Negative delay not allowed in '{raw_full}'. Delay must be non-negative (>= 0).",
                    position=start,
                    token=raw_full,
                )
            if ms > 300000:  # 5 minutes maximum safety threshold
                raise MacroParseError(
                    f"Delay exceeds maximum safety threshold (300,000 ms / 5 minutes) in '{raw_full}'.",
                    position=start,
                    token=raw_full,
                )
            actions.append(MacroAction(action_type=ActionType.DELAY, delay_ms=ms, raw_token=raw_full))
        else:
            raise MacroParseError(
                f"Unknown macro token '{raw_full}' at character position {start}. Supported tokens: {{ENTER}}, {{TAB}}, {{SPACE}}, {{BACKSPACE}}, {{DELAY <ms>}}, {{CTRL+A}}, {{CTRL+C}}, {{CTRL+V}}, {{REPEAT n}}, {{RANDOM min-max}}, {{DATE}}, {{TIME}}, {{CLIPBOARD}}.",
                position=start,
                token=raw_full,
            )

        last_end = end

    # Trailing literal text
    if last_end < len(text):
        actions.append(MacroAction(action_type=ActionType.TEXT, value=text[last_end:]))

    return actions


def generate_macro_preview(text: str) -> List[str]:
    """
    Returns a human-readable list of preview descriptions for interpreted macro commands.
    """
    try:
        actions = parse_macro(text)
        if not actions:
            return ["No macro actions (empty input)"]
        return [f"[{i + 1}] {action.preview_description()}" for i, action in enumerate(actions)]
    except MacroParseError as err:
        return [f"ERROR: {str(err)}"]
