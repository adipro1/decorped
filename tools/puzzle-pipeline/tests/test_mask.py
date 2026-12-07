from puzzle_pipeline.mask import Masker

MASKER = Masker(["Example Corp A", "ExA"], ["Gizmo Pro", "Max"], "EXA")


def test_masks_company_names_in_any_case_and_possessives():
    text = MASKER.mask("EXAMPLE CORP A said that Example Corp A’s plans and exa's team are set.")
    assert text == "[COMPANY] said that [COMPANY]’s plans and [COMPANY]'s team are set."


def test_masks_products_only_with_exact_case():
    assert MASKER.mask("Gizmo Pro users get the max benefit from Max.") == (
        "[PRODUCT] users get the max benefit from [PRODUCT]."
    )


def test_masks_ticker_after_exchange_name():
    assert "(NASDAQ: [COMPANY])" in MASKER.mask("The firm (NASDAQ: EXA) builds tools.")


def test_is_company_ignores_legal_suffixes():
    assert MASKER.is_company("Example Corp A, Inc.")
    assert not MASKER.is_company("Other Corp")
