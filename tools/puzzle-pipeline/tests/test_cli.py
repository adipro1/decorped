"""The suggest → add / drop cycle, with the classifier and network replaced by fakes."""
import json

import pytest

from puzzle_pipeline import cli
from puzzle_pipeline.config import PIPELINE_DIR

from conftest import FakeClassifier, read


@pytest.fixture
def run(repo, tmp_path, document, monkeypatch):
    monkeypatch.setattr(cli.classify, "ZeroShotClassifier", lambda model: FakeClassifier())
    monkeypatch.setattr(cli, "url_document", lambda args, config: document)
    monkeypatch.setattr(cli.Builder, "facts", lambda self, brand: None)
    monkeypatch.setattr(cli.Builder, "prefetch_facts", lambda self, brands: None)
    monkeypatch.setattr(cli, "load_config", lambda brands, root: None)
    files = [
        "--repo-root", str(repo),
        "--brands", str(PIPELINE_DIR / "brands.toml"),
        "--suggestions", str(tmp_path / "suggestions.json"),
        "--proposed", str(tmp_path / "proposed.txt"),
        "--checked", str(tmp_path / "checked.json"),
        "--no-prettier",
    ]
    return lambda *argv: cli.main([*files, *argv])


def test_from_url_adds_a_suggestion_not_a_puzzle(run, repo, tmp_path, document):
    run("from-url", document.url, "--brand", "Example Corp A")
    data = json.loads((tmp_path / "suggestions.json").read_text())
    assert [s["id"] for s in data["suggestions"]] == [1] and data["nextId"] == 2
    assert data["suggestions"][0]["puzzle"]["sourceUrl"] == document.url
    assert read(repo / "content" / "puzzles.json") == []
    assert (tmp_path / "proposed.txt").read_text() == document.url + "\n"


def test_a_suggested_url_is_not_suggested_twice(run, tmp_path, document):
    run("from-url", document.url, "--brand", "Example Corp A")
    document.sentences = []
    run("from-url", document.url, "--brand", "Example Corp A")
    assert len(json.loads((tmp_path / "suggestions.json").read_text())["suggestions"]) == 1


def test_add_appends_to_puzzles_and_removes_the_suggestion(run, repo, tmp_path, document):
    run("from-url", document.url, "--brand", "Example Corp A")
    run("add", "1", "--verified")
    puzzles = read(repo / "content" / "puzzles.json")
    assert [(p["number"], p["verified"], p["companyId"]) for p in puzzles] == [(1, True, "example-corp-a")]
    assert [c["id"] for c in read(repo / "content" / "companies.json")] == ["example-corp-a"]
    assert json.loads((tmp_path / "suggestions.json").read_text())["suggestions"] == []


def test_drop_discards_and_unknown_ids_fail(run, tmp_path, document):
    run("from-url", document.url, "--brand", "Example Corp A")
    with pytest.raises(SystemExit, match="No suggestion with id 7"):
        run("add", "7")
    run("drop", "1")
    data = json.loads((tmp_path / "suggestions.json").read_text())
    assert data["suggestions"] == [] and data["nextId"] == 2


def test_ids_accept_spaces_and_commas():
    assert cli.ids("3, 5 8") == [3, 5, 8]


def test_duplicate_ids_are_refused(run, document):
    run("from-url", document.url, "--brand", "Example Corp A")
    with pytest.raises(SystemExit, match="only once"):
        run("add", "1", "1")


def test_list_and_report(run, tmp_path, document):
    run("from-url", document.url, "--brand", "Example Corp A")
    report = tmp_path / "summary.md"
    cli.main(
        [
            "--suggestions", str(tmp_path / "suggestions.json"),
            "--proposed", str(tmp_path / "proposed.txt"),
            "--report", str(report),
            "list",
        ]
    )
    assert "### 1. Example Corp A" in report.read_text()


def test_results_beyond_max_new_stay_available(repo, document):
    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.content import Content

    builder = Builder(Content(repo), FakeClassifier(), use_wikidata=False)
    second = type(document)(**{**document.__dict__, "url": "https://example.com/news/other", "sentences": []})
    second.paragraphs = [p.replace("realign our teams", "realign our groups") for p in second.paragraphs]
    kept, _ = cli.build_all(builder, [document, second], max_new=1)
    assert len(kept) == 1
    assert builder.content.proposed == {kept[0].puzzle["sourceUrl"]}


def test_a_failing_source_is_skipped(monkeypatch, document):
    def refused(brands, start, end):
        raise cli.requests.HTTPError("403 Client Error: Forbidden")

    def broken(brands, domains, queries, start, end):
        raise ValueError("a bug in one source")

    monkeypatch.setattr(cli.edgar, "fetch", refused)
    monkeypatch.setattr(cli.news, "fetch", broken)
    monkeypatch.setattr(cli.rss, "fetch", lambda brands, start, end: [document, document])
    config = cli.load_config(PIPELINE_DIR / "brands.toml", PIPELINE_DIR.parent.parent)
    args = cli.parse_args(["suggest", "--sources", "edgar,rss,news"])
    # The other sources still run, and a URL found twice is read once.
    assert cli.fetch_documents(args, config) == [document]


def test_a_reworded_copy_of_a_statement_is_kept_once(repo, document):
    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.content import Content

    builder = Builder(Content(repo), FakeClassifier(), use_wikidata=False)
    copy = type(document)(**{**document.__dict__, "url": "https://example.com/news/copy", "sentences": []})
    copy.paragraphs = [p.replace("core priorities", "main priorities") for p in copy.paragraphs]
    kept, skipped = cli.build_all(builder, [document, copy], max_new=5)
    assert len(kept) == 1
    assert any("same statement" in s for s in skipped)


def test_turned_down_announcements_are_not_checked_again(repo, document, tmp_path):
    from datetime import date

    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.checked import Checked
    from puzzle_pipeline.content import Content

    checked = Checked(tmp_path / "checked.json")
    good_news = Builder(Content(repo), FakeClassifier(bad_news=False), use_wikidata=False)
    _, skipped = cli.build_all(good_news, [document], max_new=5, checked=checked)
    assert "not bad news" in checked.reason(document.url)
    checked.save(date(2026, 1, 20))

    class Untouchable:
        def __call__(self, *args, **kwargs):
            raise AssertionError("the classifier must not run")

    document.sentences = []
    later = Builder(Content(repo), Untouchable(), use_wikidata=False)
    kept, skipped = cli.build_all(later, [document], max_new=5, checked=Checked(tmp_path / "checked.json"))
    assert kept == [] and "in an earlier run" in skipped[0]


def test_a_skip_a_later_run_may_undo_is_not_remembered(repo, document, monkeypatch):
    from dataclasses import replace

    from puzzle_pipeline import wikidata
    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.checked import Checked
    from puzzle_pipeline.content import Content

    monkeypatch.setattr(wikidata, "facts_for", lambda brand: None)
    document.brand = replace(document.brand, country=None)
    checked = Checked(None)
    _, skipped = cli.build_all(Builder(Content(repo), FakeClassifier()), [document], max_new=5, checked=checked)
    assert "Wikidata has no country" in skipped[0]
    assert len(checked) == 0


def test_checked_announcements_expire_and_a_new_version_starts_over(tmp_path):
    from datetime import date

    from puzzle_pipeline import checked as checked_module
    from puzzle_pipeline.checked import Checked

    path = tmp_path / "checked.json"
    checked = Checked(path)
    checked.add("https://example.com/old", "2025-01-01", "not bad news (0.90)")
    checked.add("https://example.com/new", "2026-01-10", "not bad news (0.90)")
    checked.save(date(2026, 1, 20))
    assert Checked(path).reason("https://example.com/old") is None
    assert Checked(path).reason("https://example.com/new") == "not bad news (0.90)"
    checked_module.VERSION += 1
    try:
        assert len(Checked(path)) == 0
    finally:
        checked_module.VERSION -= 1


def test_one_result_per_company_and_meaning(repo, document):
    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.content import Content

    builder = Builder(Content(repo), FakeClassifier(), use_wikidata=False)
    other = type(document)(**{**document.__dict__, "url": "https://example.com/news/other", "sentences": []})
    other.paragraphs = [p.replace("As part of our efforts", "In our ongoing work") for p in other.paragraphs]
    kept, skipped = cli.build_all(builder, [document, other], max_new=5)
    assert len(kept) == 1
    assert any("same news as another result" in s for s in skipped)


def test_an_unclear_meaning_is_skipped(repo, document):
    from puzzle_pipeline.build import Builder, Skip
    from puzzle_pipeline.content import Content

    class Unsure:
        def __call__(self, text, labels, multi_label):
            return {label: (0.0 if multi_label else 0.1) for label in labels}

    with pytest.raises(Skip, match="unclear meaning"):
        Builder(Content(repo), Unsure(), use_wikidata=False).build(document)


def test_an_sec_filing_needs_a_more_certain_meaning(repo, document):
    from puzzle_pipeline.build import Builder, Skip
    from puzzle_pipeline.content import Content

    class Fairly:
        def __call__(self, text, labels, multi_label):
            return {label: (0.0 if multi_label else 0.5 if "cutting jobs" in label else 0.1) for label in labels}

    builder = Builder(Content(repo), Fairly(), use_wikidata=False)
    assert builder.build(document).meaning.label == "Layoffs"
    document.source = "edgar"
    with pytest.raises(Skip, match="unclear meaning"):
        builder.build(document)


def test_a_dry_run_saves_no_checked_announcements(run, tmp_path, document, monkeypatch):
    from datetime import date

    document.date = date.today().isoformat()  # older announcements expire from the file
    monkeypatch.setattr(cli, "fetch_documents", lambda args, config: [document])
    monkeypatch.setattr(cli.classify, "ZeroShotClassifier", lambda model: FakeClassifier(bad_news=False))
    run("suggest", "--dry-run")
    assert not (tmp_path / "checked.json").exists()
    run("suggest")
    assert "not bad news" in read_checked(tmp_path)


def read_checked(tmp_path) -> str:
    return (tmp_path / "checked.json").read_text()


def waiting_suggestion(quote: str, label: str, day: str) -> dict:
    return {
        "id": 3,
        "puzzle": {"quote": quote, "date": day, "sourceUrl": "https://example.com/news/earlier"},
        "company": {"id": "example-corp-a"},
        "meaning": {"label": label},
    }


def test_a_repeat_of_a_waiting_suggestion_is_skipped_and_remembered(repo, document, tmp_path):
    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.checked import Checked
    from puzzle_pipeline.content import Content

    checked = Checked(tmp_path / "checked.json")
    builder = Builder(Content(repo), FakeClassifier(), use_wikidata=False)
    same_story = waiting_suggestion("We are changing how we work.", "Layoffs", "2026-01-10")
    kept, skipped = cli.build_all(builder, [document], max_new=5, checked=checked, waiting=[same_story])
    assert kept == [] and "same news as suggestion 3" in skipped[0]
    assert checked.reason(document.url) == "same news as suggestion 3"


def test_the_same_meaning_weeks_apart_is_a_new_story(repo, document):
    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.content import Content

    builder = Builder(Content(repo), FakeClassifier(), use_wikidata=False)
    old_story = waiting_suggestion("We are changing how we work.", "Layoffs", "2025-10-01")
    kept, _ = cli.build_all(builder, [document], max_new=5, waiting=[old_story])
    assert len(kept) == 1


def test_a_reworded_waiting_statement_is_skipped(repo, document):
    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.content import Content

    builder = Builder(Content(repo), FakeClassifier(), use_wikidata=False)
    quote = builder.build(document).puzzle["quote"]
    document.sentences = []
    reworded = waiting_suggestion(quote.replace("core priorities", "main goals"), "Product cancelled", "2025-10-01")
    kept, skipped = cli.build_all(builder, [document], max_new=5, waiting=[reworded])
    assert kept == [] and "same statement as suggestion 3" in skipped[0]


def test_a_repeat_of_a_puzzle_is_skipped_but_another_meaning_is_kept(repo, document):
    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.content import Content

    content = Content(repo)
    content.puzzles.append(
        {
            "number": 1,
            "quote": "We are changing how we work.",
            "meaningOptions": ["Layoffs", "Price increase", "Data breach", "CEO leaving"],
            "correctMeaning": 0,
            "companyId": "example-corp-a",
            "date": "2026-01-12",
        }
    )
    kept, skipped = cli.build_all(Builder(content, FakeClassifier(), use_wikidata=False), [document], max_new=5)
    assert kept == [] and "same news as puzzle 1" in skipped[0]
    content.puzzles[0]["correctMeaning"] = 1  # "Price increase": another story of the same company
    document.sentences = []
    kept, _ = cli.build_all(Builder(content, FakeClassifier(), use_wikidata=False), [document], max_new=5)
    assert len(kept) == 1


def test_from_url_builds_a_page_even_when_it_repeats_a_waiting_story(run, tmp_path, document):
    run("from-url", document.url, "--brand", "Example Corp A")
    other = "https://example.com/news/other-outlet"
    document.url, document.sentences = other, []
    document.paragraphs = [p.replace("realign our teams", "realign our groups") for p in document.paragraphs]
    run("from-url", other, "--brand", "Example Corp A")
    assert len(read(tmp_path / "suggestions.json")["suggestions"]) == 2


def test_companies_adds_brands_with_complete_facts_and_skips_those_to_review(repo):
    from dataclasses import replace

    from puzzle_pipeline.build import Builder
    from puzzle_pipeline.config import Config, Settings
    from puzzle_pipeline.content import Content

    from conftest import BRAND

    complete = replace(BRAND, name="Example Corp B", aliases=())
    to_review = replace(BRAND, name="Example Corp C", aliases=(), review="founded may be a merger year")
    missing = replace(BRAND, name="Example Corp D", aliases=(), founded=None)
    config = Config(brands=(BRAND, complete, to_review, missing), settings=Settings())
    content = Content(repo)
    report = cli.add_companies(Builder(content, classifier=None, use_wikidata=False), config)
    assert [c["name"] for c in content.companies] == ["Example Corp A", "Example Corp B"]
    assert "Example Corp C: founded may be a merger year" in report
    assert "Example Corp D: Wikidata has no founded" in report
    content.save(prettier=False)
    assert [c["id"] for c in read(repo / "content" / "companies.json")] == ["example-corp-a", "example-corp-b"]


def test_drops_lines_of_a_pull_request_description():
    text = "## What changed\nAdds puzzles.\n\nDrops: 3, 5 8\ndrops: 8 12\nNot a Drops: line 9"
    assert cli.listed_drops(text) == [3, 5, 8, 12]
    assert cli.listed_drops("No list here") == []
    with pytest.raises(SystemExit, match='"x" is not a suggestion id'):
        cli.listed_drops("Drops: 3, x")


def test_drop_listed_checks_before_and_drops_after_merging(run, tmp_path, document):
    run("from-url", "https://example.com/news/update", "--brand", "Example Corp A")
    description = tmp_path / "pr.md"
    description.write_text("Drops: 1, 7\n")
    with pytest.raises(SystemExit, match="Not in the suggestion list: 7"):
        run("drop-listed", str(description), "--check")
    description.write_text("Drops: 1\n")
    run("drop-listed", str(description), "--check")
    assert len(waiting(tmp_path)) == 1
    description.write_text("Drops: 1, 7\n")
    run("drop-listed", str(description))
    assert waiting(tmp_path) == []


def waiting(tmp_path):
    return json.loads((tmp_path / "suggestions.json").read_text())["suggestions"]


def test_the_pull_request_template_lists_no_drops():
    template = PIPELINE_DIR.parents[1] / ".github" / "pull_request_template.md"
    assert cli.listed_drops(template.read_text()) == []
