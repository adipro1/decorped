"""The suggestion list: puzzles the pipeline built, waiting for a person to add them to puzzles.json."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from puzzle_pipeline.build import Built
from puzzle_pipeline.config import PIPELINE_DIR

DEFAULT_SUGGESTIONS_FILE = PIPELINE_DIR / "suggestions.json"


def record(built: Built, today: date) -> dict:
    """A suggestion as stored: the puzzle, its company, and what a reviewer needs to judge it."""
    facts = None
    if built.facts:
        facts = {
            "wikidata": built.facts.url,
            "employees": built.facts.employees,
            "employeesYear": built.facts.employees_year,
            "employeesSource": built.facts.employees_url or built.facts.employees_source,
        }
    return {
        "puzzle": built.puzzle,
        "company": built.company,
        "meaning": {
            "label": built.meaning.label,
            "confidence": round(built.meaning.confidence, 3),
            "scores": {k: round(v, 3) for k, v in sorted(built.meaning.scores.items(), key=lambda kv: -kv[1])[:4]},
        },
        "euphemisms": list(dict.fromkeys(built.phrases)),
        "stated": built.stated,
        "facts": facts,
        "notes": built.notes,
        "suggested": today.isoformat(),
    }


class Suggestions:
    """suggestions.json: {"nextId": n, "suggestions": [{"id": …, …}]}. Ids are never reused."""

    def __init__(self, path: Path = DEFAULT_SUGGESTIONS_FILE):
        self.path = path
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.next_id: int = data.get("nextId", 1)
        self.items: list[dict] = data.get("suggestions", [])

    def add(self, built: Built, today: date) -> dict:
        item = {"id": self.next_id, **record(built, today)}
        self.next_id += 1
        self.items.append(item)
        return item

    def take(self, ids: list[int]) -> list[dict]:
        """Removes and returns the suggestions with these ids, in the order given."""
        if len(set(ids)) != len(ids):
            raise SystemExit("Each suggestion id may appear only once")
        by_id = {s["id"]: s for s in self.items}
        if missing := [i for i in ids if i not in by_id]:
            raise SystemExit(f"No suggestion with id {', '.join(map(str, missing))}")
        self.items = [s for s in self.items if s["id"] not in ids]
        return [by_id[i] for i in ids]

    def save(self) -> None:
        data = {"nextId": self.next_id, "suggestions": self.items}
        self.path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def markdown(items: list[dict], heading: str, new_ids: frozenset[int] = frozenset()) -> str:
    """The suggestions as Markdown, for the terminal and the GitHub Actions run summary."""
    lines = [f"## {heading}", ""]
    if not items:
        return "\n".join([*lines, "No suggestions.", ""])
    for s in items:
        p, c, m = s["puzzle"], s["company"], s["meaning"]
        options = ", ".join(f"**{o}**" if i == p["correctMeaning"] else o for i, o in enumerate(p["meaningOptions"]))
        lines += [
            f"### {s['id']}. {c['name']}" + (" (new)" if s["id"] in new_ids else ""),
            "",
            f"> {p['quote']}",
            "",
            f"- Source: [{p['sourceTitle']}]({p['sourceUrl']}) ({p['date']})",
            f"- Options: {options} (classifier confidence {m['confidence']:.2f})",
            *([f"- Headline or text states: {', '.join(s['stated'])}"] if s.get("stated") else []),
            f"- Explained: {p['meaningExplained']}",
            f"- Euphemisms found: {', '.join(s['euphemisms'])}",
        ]
        if f := s.get("facts"):
            employees = ""
            if f.get("employees"):
                year = f.get("employeesYear") or "year unknown"
                source = f.get("employeesSource") or "Wikidata"
                source = f"[Wikipedia]({source})" if source.startswith("https://") else source
                employees = f" · {f['employees']:,} employees ({year}, {source})"
            lines.append(
                f"- Company: {c['country']}, founded {c['founded']}, band {c['employeesBand']}{employees} "
                f"· [Wikidata]({f['wikidata']})"
            )
        lines += [f"- ⚠️ {note}" for note in s["notes"]]
        lines.append("")
    return "\n".join(lines)
