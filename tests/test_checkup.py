from itertools import combinations
from pathlib import Path

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

from checkup import model, planner, strategies
from checkup.report import BEGIN, END, read, text
from qrouter.chips import Chip
from qrouter.greedy import route_greedy
from qrouter.simulate import noise_model, noisy_output

ROOT = Path(__file__).parent.parent
CHIPS = model.histories()


@pytest.mark.parametrize("e", [0.002, 0.03, 0.3])
def test_survival_formula_matches_the_simulator(e):
    """20 CNOTs cancel out, so without noise the answer is always 00."""
    chip, qc = Chip("pair", 2, {(0, 1): e}), QuantumCircuit(2)
    for _ in range(20):
        qc.cx(0, 1)
    assert noisy_output(route_greedy(qc, chip), chip)[0] == pytest.approx(model.survival(e, 20), abs=1e-9)


def test_measurement_error_formula_matches_the_simulator():
    """20 noisy CNOTs, then a noisy measurement of each qubit with a different error."""
    e, r0, r1, shots = 0.03, 0.05, 0.2, 200_000
    noise = noise_model(Chip("pair", 2, {(0, 1): e}))
    noise.add_readout_error([[1 - r0, r0], [r0, 1 - r0]], [0])
    noise.add_readout_error([[1 - r1, r1], [r1, 1 - r1]], [1])
    qc = QuantumCircuit(2)
    for _ in range(20):
        qc.cx(0, 1)
    qc.measure_all()
    counts = AerSimulator(noise_model=noise, seed_simulator=1).run(qc, shots=shots).result().get_counts()
    assert counts["00"] / shots == pytest.approx(model.survival(e, 20, (1 - r0) * (1 - r1)), abs=0.005)


def test_reference_batch_learns_the_measurement_errors():
    chip = CHIPS[2]
    wrong = np.random.default_rng(0).binomial(50_000, chip.new_readout)
    assert np.allclose(model.guess_readout(chip.old_readout, wrong, 50_000), chip.new_readout, atol=0.01)


def test_reference_batch_removes_false_alarms():
    chip = CHIPS[2]
    ignored, reference = (
        strategies.score(chip, strategies.run(chip, "screen", (5000,), 0, m)[5000])["false_alarms"]
        for m in ("ignored", "reference")
    )
    assert reference < ignored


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


def test_same_seed_gives_the_same_answer():
    chip = CHIPS[1]
    first = strategies.run(chip, "screen+old", (100,), 3, "reference")[100]
    planner.full_screen.cache_clear()
    assert np.array_equal(first, strategies.run(chip, "screen+old", (100,), 3, "reference")[100])


def test_updating_in_steps_equals_updating_at_once():
    chip, rng = CHIPS[1], np.random.default_rng(0)
    start = model.starting_belief(chip, True)
    a, b = rng.integers(0, 11, (2, len(chip.links)))
    ten = np.full(len(chip.links), 10)
    steps = model.update(model.update(start, a, ten, 30), b, ten, 30)
    assert np.allclose(steps, model.update(start, a + b, 2 * ten, 30), atol=1e-9)


def test_many_shots_find_the_truth():
    chip = CHIPS[2]
    belief = strategies.run(chip, "screen", (20_000,), seed=0)[20_000]
    clear = np.abs(np.log(chip.new / chip.threshold)) > 0.25  # not right at the limit
    guess = model.chance_bad(belief, chip.threshold) > 0.5
    assert (guess[clear] == chip.bad[clear]).all()


def test_starting_belief_never_uses_the_chips_own_new_data(monkeypatch):
    chip = CHIPS[2]
    before = model.starting_belief(chip, True)
    altered = model.History(chip.machine, chip.old_date, chip.new_date, chip.links, chip.old, chip.new[::-1],
                            chip.old_readout, chip.new_readout[::-1])
    monkeypatch.setattr(model, "histories", lambda: tuple(altered if h.machine == chip.machine else h for h in CHIPS))
    assert np.array_equal(before, model.starting_belief(altered, True))


def test_beliefs_are_probabilities():
    for belief in strategies.run(CHIPS[0], "adaptive", (50,), seed=1).values():
        assert np.allclose(belief.sum(axis=1), 1) and (belief >= 0).all()


def test_checkup_readme_matches_the_csv():
    out = ROOT / "results-checkup"
    readme = (ROOT / "checkup" / "README.md").read_text(encoding="utf-8")
    assert readme.split(BEGIN)[1].split(END)[0].strip() == text(read(out / "detection.csv"), read(out / "routing.csv")).strip()
