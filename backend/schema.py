from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


VALID_MOODS = {
    'stressed',
    'anxious',
    'tired',
    'overwhelmed',
    'calm',
    'motivated',
    'sad',
    'distracted',
    'low',
}


@dataclass
class MoodEntry:
    mood: str
    stress_level: int
    energy_level: int
    note: Optional[str] = None
    timestamp: Optional[str] = None

    def __post_init__(self) -> None:
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat(timespec='seconds')

        if not 1 <= self.stress_level <= 5:
            raise ValueError('stress_level must be between 1 and 5')

        if not 1 <= self.energy_level <= 5:
            raise ValueError('energy_level must be between 1 and 5')

        self.mood = self.mood.strip().lower()
        if not self.mood:
            raise ValueError('mood cannot be empty')
        if self.mood not in VALID_MOODS:
            raise ValueError(f'mood must be one of: {sorted(VALID_MOODS)}')

        if self.note is not None:
            self.note = self.note.strip() or None


@dataclass
class InterventionLog:
    mood_entry_id: int
    suggestion_name: str
    selected: bool = False
    helpful: Optional[bool] = None
    completed: bool = False
    duration_seconds: Optional[int] = None
    journal_prompt_text: Optional[str] = None
    copied_from_optional_note: bool = False
    timestamp: Optional[str] = None

    def __post_init__(self) -> None:
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat(timespec='seconds')

        if self.mood_entry_id <= 0:
            raise ValueError('mood_entry_id must be positive')

        self.suggestion_name = self.suggestion_name.strip().lower()
        if not self.suggestion_name:
            raise ValueError('suggestion_name cannot be empty')

        if self.duration_seconds is not None and self.duration_seconds < 0:
            raise ValueError('duration_seconds cannot be negative')

        if self.journal_prompt_text is not None:
            self.journal_prompt_text = self.journal_prompt_text.strip() or None
