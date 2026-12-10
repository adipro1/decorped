from puzzle_pipeline.classify import MEANINGS
from puzzle_pipeline.explain import TEMPLATES, explain


def test_every_meaning_has_a_template():
    assert set(TEMPLATES) == set(MEANINGS)


def test_uses_numbers_from_the_text():
    assert explain("Layoffs", "approximately 450 positions will be eliminated") == "The company cut about 450 jobs."
    assert explain("Price increase", "prices rise by 12% next month") == "The company raised its prices by about 12%."
    assert explain("Closing locations", "we will close 30 stores") == "The company is closing about 30 locations."


def test_falls_back_to_the_template():
    assert explain("CEO leaving", "the chief executive will step down") == TEMPLATES["CEO leaving"]


def test_numbers_in_the_quote_come_first():
    quote = "Today that means saying goodbye to around 400 colleagues."
    nearby = "About 250 positions will be affected next year."
    assert explain("Layoffs", quote, nearby) == "The company cut about 400 jobs."
    assert explain("Layoffs", "We are simplifying how we work.", nearby) == "The company cut about 250 jobs."
