"""Three ways to spend a fixed number of test runs ("shots") on one chip.

One shot tests one parallel batch once. So testing the whole chip once costs 4 shots on the
chips here, however many connections it has.
"""

import numpy as np

from .model import chance_bad, starting_belief, survival, test_length, update
from .planner import best_batch, full_screen

STEP = 10  # shots given to one batch before deciding again
STRATEGIES = {
    "screen": "Test everything, ignore old data",
    "screen+old": "Test everything, start from old data",
    "adaptive": "Choose what to test, start from old data",
}


def run(chip, strategy, budgets, seed):
    """Spend shots up to max(budgets). Returns {budget: belief} at each checkpoint."""
    rng = np.random.default_rng(seed)
    belief = starting_belief(chip, use_old_data=strategy != "screen")
    length = test_length(chip.threshold)
    right = survival(chip.new, length)  # hidden from the strategy: only used to roll the dice
    batches = full_screen(chip.links)
    out, spent, turn = {0: belief.copy()}, 0, 0
    while spent < max(budgets):
        if strategy == "adaptive":
            p = chance_bad(belief, chip.threshold)
            batch = best_batch(chip.links, 0.001 + p * (1 - p))  # test what we are least sure of
        else:
            batch = batches[turn % len(batches)]
        for link in batch:
            update(belief, link, rng.binomial(STEP, right[link]), STEP, length)
        spent += STEP
        turn += 1
        if spent in budgets:
            out[spent] = belief.copy()
    return out


def score(chip, belief):
    guess = chance_bad(belief, chip.threshold) > 0.5
    found = int((guess & chip.bad).sum())
    return {"bad": int(chip.bad.sum()), "found": found, "missed": int(chip.bad.sum()) - found,
            "false_alarms": int((guess & ~chip.bad).sum())}
