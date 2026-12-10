"""Announcements earlier runs checked and turned down, with the reason: a run skips them instead of
classifying them again. The workflows keep the file on the puzzle-suggestions branch (state.sh)."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

from puzzle_pipeline.config import PIPELINE_DIR

DEFAULT_CHECKED_FILE = PIPELINE_DIR / "checked.json"
# Raise VERSION with any change that could turn a past "no" into a "yes": quote choice, topics,
# meanings, the model. A file written under another version is ignored, so every announcement is
# checked again once.
VERSION = 1
KEEP_DAYS = 120  # longer than any search window; older announcements are never fetched again


class Checked:
    def __init__(self, path: Path | None):
        self.path = path
        self.entries: dict[str, dict[str, str]] = {}
        if path and path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("version") == VERSION:
                self.entries = data.get("announcements", {})

    def __len__(self) -> int:
        return len(self.entries)

    def reason(self, url: str) -> str | None:
        """Why an earlier run turned down the announcement at `url`, or None when none did."""
        entry = self.entries.get(url)
        return entry["reason"] if entry else None

    def add(self, url: str, day: str, reason: str) -> None:
        self.entries[url] = {"date": day, "reason": reason}

    def save(self, today: date) -> None:
        if not self.path:
            return
        oldest = (today - timedelta(days=KEEP_DAYS)).isoformat()
        kept = {url: e for url, e in sorted(self.entries.items()) if e["date"] >= oldest}
        text = json.dumps({"version": VERSION, "announcements": kept}, indent=1, ensure_ascii=False)
        self.path.write_text(text + "\n", encoding="utf-8")
