from puzzle_pipeline.config import DEFAULT_REPO_ROOT, load_config, read_industries


def test_reads_industries_from_types_ts():
    industries = read_industries(DEFAULT_REPO_ROOT)
    assert len(industries) == 12 and "gaming" in industries


def test_brands_toml_is_valid():
    config = load_config()
    names = [b.name for b in config.brands]
    assert len(names) == len(set(names))
    assert config.settings.edgar_phrases and config.settings.news_domains
    for brand in config.brands:
        assert all(feed.startswith("https://") for feed in brand.feeds)
