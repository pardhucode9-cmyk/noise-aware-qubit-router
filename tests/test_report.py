"""The published numbers must come from the CSV, and the CSV must come from the code."""

import csv
from pathlib import Path

import pytest

from qrouter.chips import make_chip
from qrouter.circuits import make_circuit
from qrouter.greedy import route_greedy
from qrouter.report import BEGIN, END, REAL_BEGIN, REAL_END, by_case, load, real_text, results_text, summary_rows
from qrouter.routed import estimated_success
from qrouter.sabre import route_sabre
from qrouter.simulate import fidelity, ideal_output, noisy_output

ROOT = Path(__file__).parent.parent
ROWS = load(ROOT / "results" / "results.csv")


def test_at_least_30_cases_in_every_setting():
    settings = by_case(ROWS)
    assert len(settings) == 15
    assert all(len(cases) >= 30 for cases in settings.values())


def test_readme_numbers_match_the_csv():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert readme.split(BEGIN)[1].split(END)[0].strip() == results_text(ROWS).strip()


def test_readme_numbers_match_the_real_chip_csv():
    rows = load(ROOT / "results-real" / "results.csv")
    assert all(len(cases) >= 30 for cases in by_case(rows).values())
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert readme.split(REAL_BEGIN)[1].split(REAL_END)[0].strip() == real_text(rows).strip()


def test_summary_csv_matches_the_results_csv():
    with open(ROOT / "results" / "summary.csv", newline="", encoding="utf-8") as f:
        saved = list(csv.DictReader(f))
    fresh = summary_rows(by_case(ROWS))
    assert len(saved) == len(fresh)
    for a, b in zip(saved, fresh):
        assert (a["setting"], a["router"]) == (b["setting"], b["router"])
        assert all(float(a[k]) == pytest.approx(b[k], abs=1e-6) for k in b if k not in ("setting", "router"))


@pytest.mark.parametrize("setting", sorted({r["setting"] for r in ROWS}))
def test_saved_rows_can_be_reproduced(setting):
    """Rerun the two routers that have no time limit, on one case, and compare with the file."""
    mine = {r["router"]: r for r in ROWS if r["setting"] == setting and r["case"] == 7}
    row = mine["greedy"]
    chip = make_chip(row["layout"], row["chip_qubits"], int(row["chip_seed"]))
    circuit = make_circuit(row["family"], row["circuit_qubits"], int(row["circuit_seed"]))
    for routed in (route_greedy(circuit, chip), route_sabre(circuit, chip, seed=7)):
        saved = mine[routed.router]
        assert len(routed.swaps) == saved["swaps"]
        assert estimated_success(routed, chip) == pytest.approx(saved["estimated_success"], abs=1e-9)
        again = fidelity(ideal_output(circuit), noisy_output(routed, chip))
        assert again == pytest.approx(saved["fidelity"], abs=1e-6)


def test_noise_aware_estimate_is_never_beaten_when_proven_for_any_layers():
    for cases in by_case(ROWS).values():
        for case in cases:
            if case["cpsat-noise"]["global_optimal"]:
                best = case["cpsat-noise"]["estimated_success"]
                assert all(best >= r["estimated_success"] - 1e-4 for r in case.values())


def test_fewest_swaps_is_never_beaten_when_proven_for_any_layers():
    for cases in by_case(ROWS).values():
        for case in cases:
            if case["cpsat-swaps"]["global_optimal"]:
                assert all(case["cpsat-swaps"]["swaps"] <= r["swaps"] for r in case.values())
