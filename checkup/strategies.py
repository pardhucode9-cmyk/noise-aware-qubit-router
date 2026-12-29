"""Three ways to spend a fixed number of test runs ("shots") on one chip.

One shot tests one parallel batch once. So testing the whole chip once costs 4 shots on the
chips here, however many connections it has.
"""

import numpy as np

from .model import chance_bad, guess_readout, starting_belief, survival, test_length, update
from .planner import best_batch, full_screen

STEP = 10  # shots given to one batch before deciding again
STRATEGIES = {
    "screen": "Test everything, ignore old data",
    "screen+old": "Test everything, start from old data",
    "adaptive": "Choose what to test, start from old data",
}
MEASUREMENT = {
    "perfect": "Perfect measurement",
    "ignored": "Real measurement errors, check-up ignores them",
    "reference": "Real measurement errors, one extra reference batch",
}


def run(chip, strategy, budgets, seed, measurement="perfect"):
    """Spend shots up to max(budgets). Returns {budget: belief} at each checkpoint.

    With measurement="reference", every fifth turn is a reference batch: prepare all qubits
    and measure them straight away, with no CNOTs. Any wrong answer is then the measurement's
    fault. Its shots count towards the budget like all others.
    """
    rng = np.random.default_rng(seed)
    start = starting_belief(chip, use_old_data=strategy != "screen")
    length = test_length(chip.threshold)
    first, second = np.array(chip.links).T
    # Hidden from the strategy: only used to roll the dice.
    misread = np.zeros_like(chip.new_readout) if measurement == "perfect" else chip.new_readout
    right = survival(chip.new, length, (1 - misread[first]) * (1 - misread[second]))

    batches = full_screen(chip.links)
    cycle = len(batches) + (measurement == "reference")
    correct, shots = np.zeros(len(chip.links)), np.zeros(len(chip.links))
    wrong, reference_shots = np.zeros(len(misread)), 0

    def believe():
        both = 1.0
        if measurement == "reference":
            r = guess_readout(chip.old_readout, wrong, reference_shots)
            both = (1 - r[first]) * (1 - r[second])
        return update(start, correct, shots, length, both)

    out, spent, turn, tested = {0: believe()}, 0, 0, 0
    while spent < max(budgets):
        if turn % cycle == len(batches):
            wrong += rng.binomial(STEP, misread)
            reference_shots += STEP
        else:
            if strategy == "adaptive":
                p = chance_bad(believe(), chip.threshold)
                batch = best_batch(chip.links, 0.001 + p * (1 - p))  # test what we are least sure of
            else:
                batch = batches[tested % len(batches)]
            tested += 1
            for link in batch:
                correct[link] += rng.binomial(STEP, right[link])
                shots[link] += STEP
        spent += STEP
        turn += 1
        if spent in budgets:
            out[spent] = believe()
    return out


def score(chip, belief):
    guess = chance_bad(belief, chip.threshold) > 0.5
    found = int((guess & chip.bad).sum())
    return {"bad": int(chip.bad.sum()), "found": found, "missed": int(chip.bad.sum()) - found,
            "false_alarms": int((guess & ~chip.bad).sum())}
