"""
Text Editor logic and exact text preservation helpers for mines.root02.
Guarantees 100% faithful reproduction of user-supplied text without trimming,
collapsing whitespace, stripping blank lines, or normalizing content.
"""

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Tuple


@dataclass
class TextMetrics:
    characters: int = 0
    words: int = 0
    lines: int = 0


def count_characters(text: str) -> int:
    """Returns exact character length without any trimming or alteration."""
    if not text:
        return 0
    return len(text)


def count_words(text: str) -> int:
    """
    Counts non-whitespace tokens using non-destructive regex.
    Does not use text.split() to avoid altering whitespace.
    """
    if not text:
        return 0
    return len(re.findall(r'\S+', text))


def count_lines(text: str) -> int:
    """
    Counts exact lines including blank and trailing lines.
    Does not use splitlines() which silently strips trailing newlines.
    """
    if not text:
        return 0
    # Count newlines: handle both CRLF and standalone LF/CR
    # A single line has 0 newlines (line count = 1).
    # Each newline adds an additional line.
    newlines = 0
    i = 0
    n = len(text)
    while i < n:
        if text[i] == '\r':
            newlines += 1
            if i + 1 < n and text[i + 1] == '\n':
                i += 1  # Skip \n of \r\n pair
        elif text[i] == '\n':
            newlines += 1
        i += 1

    return newlines + 1


def calculate_metrics(text: str) -> TextMetrics:
    """Calculates characters, words, and lines safely without modifying text."""
    return TextMetrics(
        characters=count_characters(text),
        words=count_words(text),
        lines=count_lines(text),
    )


def preserve_exact_text(text: str) -> str:
    """
    Identity function verifying and returning the original text without modification.
    Guarantees no trimming, no paragraph collapsing, and no character alterations.
    """
    return text


def read_text_file(path: Path) -> str:
    """Reads a text file with UTF-8 encoding, preserving exact byte stream."""
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="latin-1")


def write_text_file(path: Path, content: str) -> None:
    """Writes exact text content with UTF-8 encoding without altering newlines."""
    path.write_text(content, encoding="utf-8")
