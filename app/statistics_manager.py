"""
Session Statistics Manager for mines.root02.
Tracks local metrics: characters typed, words processed, lines processed,
total elapsed time, average typing speed, and completed sessions.
Completely local, private, zero telemetry.
"""

from dataclasses import dataclass, asdict
import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any

from app.settings_manager import get_default_data_dir

logger = logging.getLogger("mines.root02.Stats")


@dataclass
class StatisticsData:
    chars_typed: int = 0
    words_processed: int = 0
    lines_processed: int = 0
    total_elapsed_seconds: float = 0.0
    completed_sessions: int = 0
    average_wpm: float = 0.0


class StatisticsManager:
    """
    Manages session and lifetime statistics persistence.
    """

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or get_default_data_dir()
        self.file_path = self.data_dir / "statistics.json"
        self.stats: StatisticsData = StatisticsData()
        self.load()

    def load(self) -> StatisticsData:
        if not self.file_path.exists():
            self.stats = StatisticsData()
            self.save()
            return self.stats

        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.stats = StatisticsData(**{k: v for k, v in data.items() if hasattr(StatisticsData, k)})
        except Exception as err:
            logger.error("Failed to load statistics: %s, initializing defaults", err)
            self.stats = StatisticsData()

        return self.stats

    def save(self) -> bool:
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump(asdict(self.stats), f, indent=2)
            return True
        except Exception as err:
            logger.error("Failed to save statistics: %s", err)
            return False

    def record_session(self, chars: int, words: int, lines: int, elapsed_seconds: float):
        self.stats.chars_typed += chars
        self.stats.words_processed += words
        self.stats.lines_processed += lines
        self.stats.total_elapsed_seconds += elapsed_seconds
        self.stats.completed_sessions += 1

        # Calculate lifetime WPM (assuming 5 characters per word standard)
        if self.stats.total_elapsed_seconds > 0:
            minutes = self.stats.total_elapsed_seconds / 60.0
            total_words = self.stats.chars_typed / 5.0
            self.stats.average_wpm = round(total_words / minutes, 1)

        self.save()

    def reset(self):
        self.stats = StatisticsData()
        self.save()
