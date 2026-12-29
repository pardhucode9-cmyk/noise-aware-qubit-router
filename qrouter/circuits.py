"""Step 2: circuits.

Every circuit is broken down to one form before any router sees it:
`u` (any single-qubit gate) and `cx` (CNOT). All routers get exactly the same gates.
"""

import math

import numpy as np
from qiskit import QuantumCircuit, transpile

FAMILIES = ("ghz", "qft", "random")


def to_basic_gates(circuit):
    """Rewrite into u + cx. Level 0 means: translate only, do not optimise anything away."""
    return transpile(circuit, basis_gates=["u", "cx"], optimization_level=0)


def ghz(n):
    """(|00..0> + |11..1>) / sqrt(2): one Hadamard, then a chain of CNOTs."""
    qc = QuantumCircuit(n, name=f"ghz{n}")
    qc.h(0)
    for q in range(n - 1):
        qc.cx(q, q + 1)
    return to_basic_gates(qc)


def qft(n, value):
    """Prepare the Fourier-basis state of `value`, then undo it with the inverse QFT.

    In the Fourier-basis state every qubit is an equal mix of 0 and 1, and `value` is stored
    only in the phases. The inverse QFT turns those phases back into bits, so a perfect
    computer always outputs one bit string.

    The textbook inverse QFT ends with SWAPs that only reverse the bit order. We leave them
    out and read the bits in reverse instead: bit k of `value` ends on qubit n-1-k.
    """
    if not 0 <= value < 2**n:
        raise ValueError(f"value must be in [0, {2**n})")
    qc = QuantumCircuit(n, name=f"qft{n}-v{value}")
    for q in range(n):
        qc.h(q)
        qc.p(2 * math.pi * value * 2**q / 2**n, q)
    for q in reversed(range(n)):
        for done in reversed(range(q + 1, n)):  # remove the phase left by bits already read
            qc.cp(-math.pi / 2 ** (done - q), done, q)
        qc.h(q)
    return to_basic_gates(qc)


def random_circuit(n, seed, num_cnots=None):
    """CNOTs between random pairs, with random single-qubit gates in between."""
    rng = np.random.default_rng(seed)
    num_cnots = 2 * n if num_cnots is None else num_cnots
    qc = QuantumCircuit(n, name=f"random{n}-s{seed}")
    for q in range(n):
        qc.u(*rng.uniform(0, 2 * math.pi, 3), q)
    for _ in range(num_cnots):
        a, b = (int(q) for q in rng.choice(n, 2, replace=False))
        qc.cx(a, b)
        qc.u(*rng.uniform(0, 2 * math.pi, 3), a)
        qc.u(*rng.uniform(0, 2 * math.pi, 3), b)
    return to_basic_gates(qc)


def make_circuit(family, n, seed):
    """One seeded circuit. GHZ has nothing random in it, so its seed is ignored."""
    if not 4 <= n <= 7:
        raise ValueError("circuits have 4 to 7 qubits")
    if family == "ghz":
        return ghz(n)
    if family == "qft":
        return qft(n, int(np.random.default_rng(seed).integers(2**n)))
    if family == "random":
        return random_circuit(n, seed)
    raise ValueError(f"unknown circuit {family!r}: use one of {FAMILIES}")


def gate_list(circuit):
    """[(gate object, (qubit, ...)), ...] with plain integer qubits, in order."""
    return [
        (item.operation, tuple(circuit.find_bit(q).index for q in item.qubits))
        for item in circuit.data
    ]
