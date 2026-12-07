from puzzle_pipeline.config import Brand
from puzzle_pipeline.content import Content, problems, slug, write_json

from conftest import read

PUZZLE = {
    "quote": "We will realign our teams around our core priorities.",
    "revealSteps": ["We will realign our teams around our core priorities. More soon."],
    "meaningOptions": ["Layoffs", "Price increase", "Data breach", "CEO leaving"],
    "correctMeaning": 0,
    "meaningExplained": "The company cut jobs.",
    "companyId": "example-corp-a",
    "date": "2026-01-15",
    "sourceUrl": "https://example.com/a",
    "sourceTitle": "Example",
    "verified": False,
}
COMPANY = {"id": "example-corp-a", "name": "Example Corp A", "aliases": ["ExA"]}


def test_slug():
    assert slug("Example Corp A") == "example-corp-a"
    assert slug("Exämple’s Café & Co.") == "examples-cafe-co"


def test_add_puzzle_numbers_after_the_last(repo):
    write_json(repo / "content" / "puzzles.json", [{**PUZZLE, "number": 1, "quote": "Old."}])
    content = Content(repo)
    assert content.add_puzzle(PUZZLE)["number"] == 2
    content.save(prettier=False)
    assert [p["number"] for p in read(repo / "content" / "puzzles.json")] == [1, 2]


def test_carry_over_renumbers_and_skips_merged_puzzles(repo, tmp_path):
    previous = tmp_path / "previous.json"
    write_json(previous, [{**PUZZLE, "number": 1}, {**PUZZLE, "number": 2, "quote": "Kept.", "sourceUrl": "https://example.com/b"}])
    write_json(repo / "content" / "puzzles.json", [{**PUZZLE, "number": 1}])
    content = Content(repo)
    assert [p["quote"] for p in content.carry_over(previous, None)] == ["Kept."]
    assert [(p["number"], p["quote"]) for p in content.puzzles] == [(1, PUZZLE["quote"]), (2, "Kept.")]


def test_company_for_matches_names_and_aliases(repo):
    write_json(repo / "content" / "companies.json", [COMPANY])
    assert Content(repo).company_for(Brand("ExA", "tech"))["id"] == "example-corp-a"


def test_problems_catch_company_names():
    bad = {**PUZZLE, "revealSteps": ["ExA will realign."]}
    assert problems(bad, COMPANY) == ['reveal step names the company ("ExA")']
    assert problems(PUZZLE, COMPANY) == []


def test_proposed_sources_are_remembered(repo, tmp_path):
    proposed = tmp_path / "proposed.txt"
    proposed.write_text("https://example.com/rejected\n")
    content = Content(repo)
    content.load_proposed(proposed)
    assert content.has_source("https://example.com/rejected")
    content.add_puzzle(PUZZLE)
    content.save(prettier=False)
    assert proposed.read_text().splitlines() == ["https://example.com/a", "https://example.com/rejected"]
