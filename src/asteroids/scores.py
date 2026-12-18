"""The local high score table."""

import json
import sys
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

import pygame

MAX_ENTRIES = 5
INITIALS_LENGTH = 3
# Bump the version if scoring rules change, so old scores aren't compared with new ones.
STORAGE_KEY = "asteroids.scores.v2"


@dataclass(eq=False)  # Entries with equal values are still different games.
class Entry:
    score: int
    date: str
    initials: str = ""
    level: int = 1


class FileStorage:
    def __init__(self, path: Path):
        self.path = path

    def load(self) -> str | None:
        return self.path.read_text(encoding="utf-8") if self.path.exists() else None

    def save(self, text: str) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Write to a temporary file first, so a crash can't leave half a table.
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(self.path)


class BrowserStorage:
    """The browser's localStorage, available in the pygbag build."""

    def __init__(self, window):
        self.window = window

    def load(self) -> str | None:
        value = self.window.localStorage.getItem(STORAGE_KEY)
        return None if value is None else str(value)

    def save(self, text: str) -> None:
        self.window.localStorage.setItem(STORAGE_KEY, text)


def default_storage():
    if sys.platform == "emscripten":
        import platform

        return BrowserStorage(platform.window)
    folder = pygame.system.get_pref_path("deuvarney", "Asteroids")
    return FileStorage(Path(folder) / f"{STORAGE_KEY}.json")


class Scoreboard:
    """
    The best scores, highest first.

    Problems with storage are reported and otherwise ignored, so they never stop the game.
    """

    def __init__(self, storage):
        self.storage = storage
        self.entries: list[Entry] = self._load()

    def _load(self) -> list[Entry]:
        try:
            text = self.storage.load()
            if text is None:
                return []
            entries = [
                Entry(
                    int(item["score"]),
                    str(item["date"]),
                    str(item["initials"]),
                    int(item["level"]),
                )
                for item in json.loads(text)
            ]
        except Exception as error:  # Unreadable storage or damaged data.
            print(f"Could not load high scores: {error}")
            return []
        return sorted(entries, key=lambda entry: -entry.score)[:MAX_ENTRIES]

    def save(self) -> None:
        try:
            self.storage.save(json.dumps([asdict(entry) for entry in self.entries]))
        except Exception as error:  # Full disk, private browsing and so on.
            print(f"Could not save high scores: {error}")

    def qualifies(self, score: int) -> bool:
        if score <= 0:
            return False
        return len(self.entries) < MAX_ENTRIES or score > self.entries[-1].score

    def add(self, score: int, level: int = 1) -> Entry | None:
        """Record a score and save. Returns the new entry, or None if it didn't make the table."""
        if not self.qualifies(score):
            return None
        entry = Entry(score, date.today().isoformat(), level=level)
        # An earlier score stays ahead of a later one that ties it.
        position = sum(existing.score >= score for existing in self.entries)
        self.entries.insert(position, entry)
        del self.entries[MAX_ENTRIES:]
        self.save()
        return entry
