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
