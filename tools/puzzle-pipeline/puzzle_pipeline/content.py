"""Reads and writes content/puzzles.json and content/companies.json (new puzzles go at the end)."""
from __future__ import annotations

import json
import logging
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

from puzzle_pipeline.config import DEFAULT_REPO_ROOT, Brand, read_option_count
from puzzle_pipeline.documents import mentions, plain

log = logging.getLogger(__name__)

MEANING_OPTION_COUNT = read_option_count(DEFAULT_REPO_ROOT)


def slug(name: str) -> str:
    """Company id as content-rules.ts requires: lowercase words joined by hyphens ("coca-cola")."""
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    text = re.sub(r"['’]", "", text.lower())
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def read_json(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def write_json(path: Path, data: list[dict]) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def problems(puzzle: dict, company: dict) -> list[str]:
    """The checks of scripts/content-rules.ts that the pipeline can fail, run before writing.
    `npm run validate` stays the final check."""
    found = []
    options = puzzle["meaningOptions"]
    if len(options) != MEANING_OPTION_COUNT or len({o.strip().lower() for o in options}) != MEANING_OPTION_COUNT:
        found.append("needs 4 different meaning options")
    if not 0 <= puzzle["correctMeaning"] < MEANING_OPTION_COUNT:
        found.append("correctMeaning out of range")
    if not puzzle["sourceUrl"].startswith("https://"):
        found.append("sourceUrl is not https")
    if not puzzle["revealSteps"]:
        found.append("no reveal steps")
    for name in [company["name"], *company["aliases"]]:
        for label, text in [("quote", puzzle["quote"]), *(("reveal step", s) for s in puzzle["revealSteps"])]:
            if mentions(text, name):
                found.append(f'{label} names the company ("{name}")')
    return found


class Content:
    """The two content files of a repository checkout."""

    def __init__(self, repo_root: Path):
        self.puzzles_path = repo_root / "content" / "puzzles.json"
        self.companies_path = repo_root / "content" / "companies.json"
        self.repo_root = repo_root
        self.puzzles = read_json(self.puzzles_path)
        self.companies = read_json(self.companies_path)
        self.added_puzzles: list[dict] = []
        self.added_companies: list[dict] = []
        self.proposed: set[str] = set()  # source URLs proposed before, including rejected ones
        self.proposed_path: Path | None = None
        self.reserved_quotes: set[str] = set()

    def has_quote(self, quote: str) -> bool:
        key = plain(quote)
        return key in self.reserved_quotes or any(plain(p.get("quote", "")) == key for p in self.puzzles)

    def has_source(self, url: str) -> bool:
        return url in self.proposed or any(p.get("sourceUrl") == url for p in self.puzzles)

    def load_proposed(self, path: Path) -> None:
        """Reads the list of source URLs the pipeline proposed before (one per line). A candidate a
        reviewer dropped stays in this list, so later runs do not suggest it again."""
        self.proposed_path = path
        if path.exists():
            self.proposed = {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}

    def company_for(self, brand: Brand) -> dict | None:
        names = {n.casefold() for n in brand.names}
        for c in self.companies:
            known = {n.casefold() for n in [c["name"], *c.get("aliases", [])]}
            if c["id"] == slug(brand.name) or known & names:
                return c
        return None

    def company_for_id(self, company_id: str) -> dict | None:
        return next((c for c in self.companies if c["id"] == company_id), None)

    def add_company(self, company: dict) -> None:
        if not any(c["id"] == company["id"] for c in self.companies):
            self.companies.append(company)
            self.added_companies.append(company)

    def add_puzzle(self, puzzle: dict) -> dict:
        """Appends at the end with the next number (puzzles.json is append-only)."""
        puzzle = {"number": len(self.puzzles) + 1, **{k: v for k, v in puzzle.items() if k != "number"}}
        self.puzzles.append(puzzle)
        self.added_puzzles.append(puzzle)
        self.proposed.add(puzzle["sourceUrl"])
        return puzzle

    def reserve(self, url: str, quote: str) -> None:
        """Marks an announcement and quote as taken by a suggestion, so no later puzzle repeats them."""
        self.proposed.add(url)
        self.reserved_quotes.add(plain(quote))

    def save_proposed(self) -> None:
        if self.proposed_path:
            self.proposed_path.write_text("".join(f"{url}\n" for url in sorted(self.proposed)), encoding="utf-8")

    def save(self, prettier: bool = True) -> None:
        write_json(self.puzzles_path, self.puzzles)
        write_json(self.companies_path, self.companies)
        self.save_proposed()
        if prettier:
            format_with_prettier(self.repo_root, [self.puzzles_path, self.companies_path])


def format_with_prettier(repo_root: Path, files: list[Path]) -> None:
    """Formats the JSON like the rest of the repository, so `npm run lint` passes. Needs `npm ci`."""
    binary = repo_root / "node_modules" / ".bin" / "prettier"
    npx = shutil.which("npx")
    if binary.exists():
        cmd = [str(binary)]
    elif npx:
        cmd = [npx, "--no-install", "prettier"]
    else:
        log.warning("Prettier not found: run `npm ci`, then `npm run format`")
        return
    result = subprocess.run([*cmd, "--write", *map(str, files)], cwd=repo_root, capture_output=True, text=True)
    if result.returncode != 0:
        log.warning("Prettier failed: %s", result.stderr.strip())
