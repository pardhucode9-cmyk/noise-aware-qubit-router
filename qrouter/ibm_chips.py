"""Small pieces of real IBM chips, with the error rates IBM measured on them.

qiskit-ibm-runtime ships saved calibration snapshots ("fake backends"). Reading them needs no
account and no internet. Real chips have 100+ qubits, too many for the exact solver, so we cut
out connected patches of a few qubits.
"""

import warnings
from functools import cache

import numpy as np

from .chips import Chip

MACHINES = {
    "fake_brisbane": "Brisbane, Eagle chip, snapshot February 2025",
    "fake_kingston": "Kingston, Heron chip, snapshot April 2026",
    "fake_chicago": "Chicago, Nighthawk chip (square grid), snapshot November 2026",
}
BROKEN = 0.5  # IBM reports error 1.0 for a connection that is not working


@cache
def measured_errors(machine):
    """{(a, b): error} for every working connection, converted to this project's meaning.

    IBM reports the average gate infidelity r. We need e, the chance that a Pauli error hits.
    For a two-qubit depolarizing error, e = 5/4 * r (a test checks this).
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        from qiskit_ibm_runtime.fake_provider import FakeProviderForBackendV2

        target = FakeProviderForBackendV2().backend(machine).target
    gate = next(g for g in ("cz", "ecr", "cx") if g in target.operation_names)
    reported = {}
    for pair, info in target[gate].items():
        if info is not None and info.error is not None:
            reported.setdefault(tuple(sorted(pair)), []).append(info.error)
    averages = {pair: float(np.mean(values)) for pair, values in reported.items()}
    return {pair: 1.25 * r for pair, r in averages.items() if r < BROKEN}


def patch(machine, size, seed):
    """A random connected patch. Returns (chip, its qubit numbers on the real machine)."""
    errors = measured_errors(machine)
    neighbours = {}
    for a, b in errors:
        neighbours.setdefault(a, set()).add(b)
        neighbours.setdefault(b, set()).add(a)
    rng = np.random.default_rng(seed)
    while True:
        chosen = [int(rng.choice(sorted(neighbours)))]
        while len(chosen) < size:
            border = sorted(set().union(*(neighbours[q] for q in chosen)) - set(chosen))
            if not border:
                break  # a cut-off corner of the machine: start again somewhere else
            chosen.append(int(rng.choice(border)))
        if len(chosen) == size:
            break
    chosen.sort()
    new = {q: i for i, q in enumerate(chosen)}
    inside = {(new[a], new[b]): e for (a, b), e in errors.items() if a in new and b in new}
    return Chip(f"{machine}-patch{seed}", size, inside), chosen
