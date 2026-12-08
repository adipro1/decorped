from puzzle_pipeline.wikidata import employees_band, infobox_employees, parse_facts


def test_employee_bands_match_types_ts():
    assert [employees_band(n) for n in (999, 1_000, 49_999, 50_000, 500_000, 500_001)] == [1, 2, 3, 4, 5, 6]


def test_parse_facts_takes_earliest_founding_and_latest_count():
    rows = [
        {"inception": "1998-03-01T00:00:00Z", "country": "GB", "employees": "900", "employeesDate": "2019-01-01T00:00:00Z"},
        {"inception": "2001-01-01T00:00:00Z", "hqCountry": "US", "employees": "1500", "employeesDate": "2024-01-01T00:00:00Z"},
    ]
    facts = parse_facts("Q1", rows, [{"label": "Gizmo Pro"}, {"label": "X"}])
    assert (facts.founded, facts.country, facts.employees, facts.employees_year) == (1998, "US", 1500, 2024)
    assert facts.related_names == ["Gizmo Pro"]


def test_infobox_employees():
    assert infobox_employees("| num_employees = 2,145<ref>Annual report</ref> (2025)\n") == (2145, 2025)
    assert infobox_employees("| num_employees = {{circa}} 300\n") == (300, None)
    assert infobox_employees("| founder = Someone\n") is None
