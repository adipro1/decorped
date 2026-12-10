"""Writes meaningExplained: one plain sentence, with numbers taken from the quote, or else from the
announcement around it."""
from __future__ import annotations

import re

NUMBER = r"(?:approximately |about |roughly |nearly |more than |over |around |up to )?(\d[\d,.]*(?: (?:thousand|million|billion))?)"
PERCENT = r"(\d+(?:\.\d+)?) ?(?:%|percent)"

PATTERNS: dict[str, list[tuple[str, str]]] = {
    "Layoffs": [
        (rf"{NUMBER} (?:employees|jobs|positions|roles|people|team members|workers|colleagues|staffers)", "jobs"),
        (rf"{PERCENT} of (?:its|our|the company's) (?:global )?(?:workforce|employees|staff|headcount)", "share"),
    ],
    "Closing locations": [(rf"{NUMBER} (?:stores|locations|restaurants|offices|sites|shops|plants|factories)", "count")],
    "Price increase": [(rf"{PERCENT}", "share"), (r"(\$\d[\d,.]*)", "price")],
    "Data breach": [(rf"{NUMBER} (?:customers|users|accounts|people|individuals|members)", "count")],
}

TEMPLATES: dict[str, str] = {
    "Layoffs": "The company cut jobs.",
    "Price increase": "The company raised its prices.",
    "Product cancelled": "The company cancelled a product.",
    "Service shutting down": "The company is shutting down a service.",
    "Data breach": "Hackers got into the company's systems and data.",
    "Launch delayed": "The company delayed a launch.",
    "CEO leaving": "A top boss is leaving the company.",
    "Closing locations": "The company is closing stores, offices or factories.",
    "Profits falling": "The company made less money than it hoped.",
    "Feature removed": "The company removed a feature people used.",
    "Company being sold": "The company, or part of it, is being sold.",
    "Smaller for same price": "Customers get less for the same price.",
    "Event cancelled": "The company cancelled an event.",
    "Service outage": "The company's service stopped working for many people.",
}


def find(text: str, label: str) -> dict[str, str]:
    found: dict[str, str] = {}
    for pattern, key in PATTERNS.get(label, []):
        if key not in found and (m := re.search(pattern, text, re.I)):
            found[key] = m.group(1).rstrip(".,")
    return found


def explain(label: str, quote: str, nearby: str = "") -> str:
    """The template for `label`, filled with numbers the announcement gives. Numbers in the quote come
    first, and then none from `nearby` (the sentences around it), which may count something else,
    such as next year's plans."""
    n = find(quote, label) or find(nearby, label)
    if label == "Layoffs" and "jobs" in n and "share" in n:
        return f"The company cut about {n['jobs']} jobs, roughly {n['share']}% of its staff."
    if label == "Layoffs" and "jobs" in n:
        return f"The company cut about {n['jobs']} jobs."
    if label == "Layoffs" and "share" in n:
        return f"The company cut about {n['share']}% of its staff."
    if label == "Closing locations" and "count" in n:
        return f"The company is closing about {n['count']} locations."
    if label == "Price increase" and "share" in n:
        return f"The company raised its prices by about {n['share']}%."
    if label == "Data breach" and "count" in n:
        return f"Hackers got into the company's systems, affecting about {n['count']} people."
    return TEMPLATES[label]
