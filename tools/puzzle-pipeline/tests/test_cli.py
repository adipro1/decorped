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
    monkeypatch.setattr(cli, "load_config", lambda brands, root: None)
    files = [
        "--repo-root", str(repo),
        "--brands", str(PIPELINE_DIR / "brands.toml"),
        "--suggestions", str(tmp_path / "suggestions.json"),
        "--proposed", str(tmp_path / "proposed.txt"),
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
    def refused(*args):
        raise cli.requests.HTTPError("403 Client Error: Forbidden")

    monkeypatch.setattr(cli.edgar, "fetch", refused)
    monkeypatch.setattr(cli.rss, "fetch", lambda brands, start, end: [document])
    config = cli.load_config(PIPELINE_DIR / "brands.toml", PIPELINE_DIR.parent.parent)
    args = cli.parse_args(["suggest", "--sources", "edgar,rss"])
    assert cli.fetch_documents(args, config) == [document]
