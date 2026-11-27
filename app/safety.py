"""
Safety and Windows Security Policy module for mines.root02.
Enforces standard user permissions, input validation, and UAC/UIPI compatibility checks.
"""

from dataclasses import dataclass
from typing import Tuple, List, Optional


@dataclass
class ValidationResult:
    is_valid: bool
    error_message: Optional[str] = None
    warnings: List[str] = None

    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


def validate_typing_request(text: str, mode: str, countdown_seconds: int) -> ValidationResult:
    """
    Validates text input, typing mode, and configuration before starting typing.
    """
    warnings: List[str] = []

    if text is None or len(text.strip()) == 0:
        return ValidationResult(
            is_valid=False,
            error_message="Cannot start typing: Text editor is empty. Please enter, paste, or load text first."
        )

    valid_modes = ["human", "fast", "paste", "fixed", "macro"]
    if mode.lower() not in valid_modes:
        return ValidationResult(
            is_valid=False,
            error_message=f"Invalid typing mode '{mode}'. Choose from: {', '.join(valid_modes)}."
        )

    if countdown_seconds < 0:
        return ValidationResult(
            is_valid=False,
            error_message="Countdown duration cannot be negative."
        )

    if countdown_seconds > 60:
        warnings.append("Countdown duration is very long (> 60 seconds).")

    # Check for excessive payload
    if len(text) > 1000000:
        warnings.append("Text is larger than 1MB. In Fast or Human-like mode, typing may take an extended period. Consider Paste Mode.")

    # Check for unprintable characters
    has_unprintable = any(ord(c) < 32 and c not in ('\r', '\n', '\t') for c in text)
    if has_unprintable:
        warnings.append("Text contains non-printable control characters which may be ignored or cause unexpected behavior in target applications.")

    return ValidationResult(is_valid=True, warnings=warnings)


def explain_windows_uipi_limitation() -> str:
    """
    Returns an educational explanation of Windows User Interface Privilege Isolation (UIPI).
    """
    return (
        "Note on Windows Security:\n"
        "mines.root02 runs safely as a standard, non-elevated Windows application.\n"
        "Windows security policy (UIPI) prevents standard user applications from sending "
        "simulated keystrokes to elevated (Run as Administrator) windows such as elevated "
        "Command Prompt, Task Manager, or elevated IDEs. If your keystrokes are not appearing "
        "in such a window, it is because Windows is protecting that process from synthetic input."
    )
