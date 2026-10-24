"""
Macro Parser for Mines.Root02
Supports tokens:
- {ENTER}
- {TAB}
- {SPACE}
- {BACKSPACE}
- {DELAY <ms>} (delay in milliseconds, e.g. {DELAY 500})

Safe parsing, strict validation, zero shell execution.
"""

from dataclasses import dataclass
from enum import Enum
import re
from typing import List, Optional


class ActionType(str, Enum):
    TEXT = "TEXT"
    KEY_ENTER = "KEY_ENTER"
    KEY_TAB = "KEY_TAB"
    KEY_SPACE = "KEY_SPACE"
    KEY_BACKSPACE = "KEY_BACKSPACE"
    DELAY = "DELAY"


@dataclass
class MacroAction:
    action_type: ActionType
    value: str = ""
    delay_ms: int = 0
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
                f"Unknown macro token '{raw_full}' at character position {start}. Supported tokens: {{ENTER}}, {{TAB}}, {{SPACE}}, {{BACKSPACE}}, {{DELAY <ms>}}.",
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
