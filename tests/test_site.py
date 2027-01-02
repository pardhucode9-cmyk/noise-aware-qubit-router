"""The website must match the saved results, like the README does."""

import json

import pytest

import make_site


def test_pages_are_up_to_date():
    for name, page in zip(make_site.PAGES, make_site.build()):
        assert (make_site.DOCS / name).read_text(encoding="utf-8") == page, "run python make_site.py"


def test_example_agrees_with_the_saved_results():
    """The solver may return another equally good route, so allow a small difference."""
    example = json.loads((make_site.DOCS / "example.json").read_text(encoding="utf-8"))
    setting, case = make_site.EXAMPLE
    rows = make_site.load(make_site.HERE / "results-real" / "results.csv")
    for r in rows:
        if (r["setting"], r["case"]) == (setting, case):
            route = example["routes"][r["router"]]
            assert route["swaps"] == r["swaps"]
            assert route["fidelity"] == pytest.approx(r["fidelity"], abs=0.03)
            assert sum(n for *_, n in route["cnots"]) == r["cnots"]


def test_example_really_is_the_largest_gain():
    rows = make_site.load(make_site.HERE / "results-real" / "results.csv")
    best = max(
        (c["cpsat-noise"]["fidelity"] - c["cpsat-swaps"]["fidelity"], s, c["greedy"]["case"])
        for s, cases in make_site.by_case(rows).items() for c in cases
    )
    assert best[1:] == make_site.EXAMPLE
