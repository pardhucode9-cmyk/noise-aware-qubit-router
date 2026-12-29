"""What we know about each connection, and how a test changes it.

Every connection has a true error rate e that we never see directly. We keep a list of
possible values (GRID) and a probability for each one. A test updates those probabilities
with Bayes' rule.
"""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np

GRID = np.geomspace(0.0003, 0.9, 80)  # possible error rates
BAD_FACTOR = 3  # "bad" = more than 3 times the chip's old median error
BUCKETS = 4  # old error rates are sorted into this many groups to learn how they change


@dataclass(frozen=True)
class History:
    """One real chip at two dates."""

    machine: str
    old_date: str
    new_date: str
    links: tuple  # ((a, b), ...)
    old: np.ndarray  # error rate per connection at the old date
    new: np.ndarray  # the "truth" the tests try to discover
    old_readout: np.ndarray  # chance of misreading each qubit at the old date
    new_readout: np.ndarray  # the same at the new date, also hidden from the tests

    @property
    def threshold(self):
        return BAD_FACTOR * float(np.median(self.old))

    @property
    def bad(self):
        return self.new > self.threshold

    @property
    def months(self):
        (y1, m1), (y2, m2) = (map(int, d.split("-")[:2]) for d in (self.old_date, self.new_date))
        return 12 * (y2 - y1) + m2 - m1


@cache
def histories():
    raw = json.loads((Path(__file__).parent / "snapshots.json").read_text(encoding="utf-8"))
    out = []
    for r in raw:
        links = np.array([x[2:] for x in r["links"]])
        # 5/4 turns IBM's average gate infidelity into our error rate (see qrouter/ibm_chips.py).
        # A broken connection is reported as 1.0 and is capped at 0.9.
        old, new = (np.clip(1.25 * links[:, i], GRID[0], GRID[-1]) for i in (0, 1))
        out.append(History(r["machine"], r["old_date"], r["new_date"],
                           tuple((a, b) for a, b, *_ in r["links"]), old, new,
                           np.clip(r["old_readout"], 0, 0.5), np.clip(r["new_readout"], 0, 0.5)))
    return tuple(out)


def survival(e, length, both_read=1.0):
    """Chance that a test gives the right answer after `length` CNOTs with error rate e.

    This is the standard randomized-benchmarking curve for two qubits: it falls from 1 to 1/4,
    where the output is random. `both_read` is the chance that both qubits are measured
    correctly. It lowers the start of the curve but not the end: misreading a random result
    still gives a random result. (This assumes 0 and 1 are misread equally often.)
    """
    return 0.25 + (both_read - 0.25) * np.clip(1 - 16 / 15 * e, 0, 1) ** length


def test_length(threshold):
    """Long enough that a connection right at the threshold has clearly started to fail."""
    return max(2, round(1 / (16 / 15 * threshold)))


def update(start, correct, shots, length, both_read=1.0):
    """Bayes' rule for every connection at once, from all its results so far.

    Scale each possible error rate by how well it explains `correct` right answers out of
    `shots`, then make the probabilities add up to 1 again.
    """
    read = np.broadcast_to(both_read, len(start))[:, None]
    p = np.clip(survival(GRID[None, :], length, read), 1e-12, 1 - 1e-12)
    log = np.log(start + 1e-300) + correct[:, None] * np.log(p) + (shots - correct)[:, None] * np.log(1 - p)
    belief = np.exp(log - log.max(axis=1, keepdims=True))
    return belief / belief.sum(axis=1, keepdims=True)


def guess_readout(old, wrong, shots, trust=20):
    """Estimated chance of misreading each qubit. The old value counts like `trust` earlier shots."""
    return (wrong + trust * old) / (shots + trust)


def chance_bad(belief, threshold):
    return belief[:, GRID > threshold].sum(axis=1)


def average_error(belief):
    return belief @ GRID


def starting_belief(chip, use_old_data):
    """Belief before any test, learned only from OTHER chips, so there is no peeking.

    With old data: a connection that used to be in group g (say, the worst quarter) gets the
    spread of new error rates seen for group g on other chips. Without: everyone gets the overall
    spread. Rates are taken relative to the chip's old median. Chips with a similar gap between
    their two dates are used, because a month changes less than a year.
    """
    others = [h for h in histories() if h.machine != chip.machine and (h.months <= 2) == (chip.months <= 2)]
    ratio = np.concatenate([h.new / np.median(h.old) for h in others])
    group = np.concatenate([_groups(h) for h in others])
    edges = np.log(GRID)
    mine = _groups(chip) if use_old_data else np.zeros(len(chip.links), int)
    table = []
    for g in range(BUCKETS):
        seen = np.log(np.clip(ratio[group == g] if use_old_data else ratio, 1e-4, None) * np.median(chip.old))
        spread = np.exp(-0.5 * ((edges[:, None] - seen[None, :]) / 0.35) ** 2).sum(axis=1)
        table.append((spread + 0.01 * spread.max()) / (spread + 0.01 * spread.max()).sum())
    return np.array(table)[mine]


def _groups(h):
    rank = np.argsort(np.argsort(h.old, kind="stable"))
    return rank * BUCKETS // len(rank)
