from itertools import combinations
from pathlib import Path

import numpy as np
import pytest
from qiskit import QuantumCircuit

from checkup import model, planner, strategies
from checkup.report import BEGIN, END, read, text
from qrouter.chips import Chip
from qrouter.greedy import route_greedy
from qrouter.simulate import noisy_output

ROOT = Path(__file__).parent.parent
CHIPS = model.histories()


@pytest.mark.parametrize("e", [0.002, 0.03, 0.3])
def test_survival_formula_matches_the_simulator(e):
    """20 CNOTs cancel out, so without noise the answer is always 00."""
    chip, qc = Chip("pair", 2, {(0, 1): e}), QuantumCircuit(2)
    for _ in range(20):
        qc.cx(0, 1)
    assert noisy_output(route_greedy(qc, chip), chip)[0] == pytest.approx(model.survival(e, 20), abs=1e-9)


@pytest.mark.parametrize("chip", CHIPS, ids=lambda c: c.machine)
def test_batches_cover_everything_and_never_clash(chip):
    batches = planner.full_screen(chip.links)
    assert sorted(i for b in batches for i in b) == list(range(len(chip.links)))
    joined = {frozenset(x) for x in chip.links}
    picks = [*batches, planner.best_batch(chip.links, np.random.default_rng(0).random(len(chip.links)))]
    for batch in picks:
        for i, j in combinations(batch, 2):  # checked from scratch, not with the planner's own groups
            (a, b), (c, d) = chip.links[i], chip.links[j]
            assert not {a, b} & {c, d}
            assert not any(frozenset((p, q)) in joined for p in (a, b) for q in (c, d))
    assert len(batches) == max(map(len, planner.cliques(chip.links)))  # so fewer is impossible


def test_many_shots_find_the_truth():
    chip = CHIPS[2]
    belief = strategies.run(chip, "screen", (20_000,), seed=0)[20_000]
    clear = np.abs(np.log(chip.new / chip.threshold)) > 0.25  # not right at the limit
    guess = model.chance_bad(belief, chip.threshold) > 0.5
    assert (guess[clear] == chip.bad[clear]).all()


def test_starting_belief_never_uses_the_chips_own_new_data(monkeypatch):
    chip = CHIPS[2]
    before = model.starting_belief(chip, True)
    altered = model.History(chip.machine, chip.old_date, chip.new_date, chip.links, chip.old, chip.new[::-1])
    monkeypatch.setattr(model, "histories", lambda: tuple(altered if h.machine == chip.machine else h for h in CHIPS))
    assert np.array_equal(before, model.starting_belief(altered, True))


def test_beliefs_are_probabilities():
    for belief in strategies.run(CHIPS[0], "adaptive", (50,), seed=1).values():
        assert np.allclose(belief.sum(axis=1), 1) and (belief >= 0).all()


def test_checkup_readme_matches_the_csv():
    out = ROOT / "results-checkup"
    readme = (ROOT / "checkup" / "README.md").read_text(encoding="utf-8")
    assert readme.split(BEGIN)[1].split(END)[0].strip() == text(read(out / "detection.csv"), read(out / "routing.csv")).strip()
