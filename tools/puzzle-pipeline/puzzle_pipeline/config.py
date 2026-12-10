"""Loads the watched brands (brands.toml) and the game's content contract (src/shared/types.ts)."""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_REPO_ROOT = PIPELINE_DIR.parent.parent
DEFAULT_BRANDS_FILE = PIPELINE_DIR / "brands.toml"


@dataclass(frozen=True)
class Brand:
    name: str
    industry: str
    ticker: str | None = None
    aliases: tuple[str, ...] = ()
    products: tuple[str, ...] = ()
    feeds: tuple[str, ...] = ()
    wikidata: str | None = None
    country: str | None = None
    founded: int | None = None
    employees_band: int | None = None
    review: str | None = None  # a company fact still to check (see brands.toml)

    @property
    def names(self) -> tuple[str, ...]:
        """The company's name and aliases: every string that must become [COMPANY]."""
        return (self.name, *self.aliases)


@dataclass(frozen=True)
class Settings:
    news_domains: tuple[str, ...] = ()
    news_queries: tuple[str, ...] = ()


@dataclass(frozen=True)
class Config:
    brands: tuple[Brand, ...]
    settings: Settings

    def brand(self, name: str) -> Brand:
        wanted = name.casefold()
        for b in self.brands:
            if wanted in (n.casefold() for n in b.names) or wanted == (b.ticker or "").casefold():
                return b
        raise KeyError(f'No brand "{name}" in brands.toml')


def read_option_count(repo_root: Path) -> int:
    """Reads MEANING_OPTION_COUNT from src/shared/types.ts."""
    source = (repo_root / "src" / "shared" / "types.ts").read_text(encoding="utf-8")
    match = re.search(r"export const MEANING_OPTION_COUNT = (\d+);", source)
    if not match:
        raise RuntimeError("Could not find MEANING_OPTION_COUNT in src/shared/types.ts")
    return int(match.group(1))


def read_industries(repo_root: Path) -> tuple[str, ...]:
    """Reads the INDUSTRIES list from src/shared/types.ts, so the pipeline never keeps its own copy."""
    source = (repo_root / "src" / "shared" / "types.ts").read_text(encoding="utf-8")
    match = re.search(r"export const INDUSTRIES = \[(.*?)\]", source, re.S)
    if not match:
        raise RuntimeError("Could not find INDUSTRIES in src/shared/types.ts")
    return tuple(re.findall(r"'([a-z-]+)'", match.group(1)))


def load_config(brands_file: Path = DEFAULT_BRANDS_FILE, repo_root: Path = DEFAULT_REPO_ROOT) -> Config:
    data = tomllib.loads(brands_file.read_text(encoding="utf-8"))
    industries = read_industries(repo_root)
    brands = []
    for raw in data.get("brand", []):
        brand = Brand(
            name=raw["name"],
            industry=raw["industry"],
            ticker=raw.get("ticker"),
            aliases=tuple(raw.get("aliases", ())),
            products=tuple(raw.get("products", ())),
            feeds=tuple(raw.get("feeds", ())),
            wikidata=raw.get("wikidata"),
            country=raw.get("country"),
            founded=raw.get("founded"),
            employees_band=raw.get("employeesBand"),
            review=raw.get("review"),
        )
        if brand.industry not in industries:
            raise ValueError(f'{brand.name}: industry "{brand.industry}" is not one of {industries}')
        brands.append(brand)
    s = data.get("settings", {})
    settings = Settings(
        news_domains=tuple(s.get("news_domains", ())),
        news_queries=tuple(s.get("news_queries", ())),
    )
    return Config(brands=tuple(brands), settings=settings)
