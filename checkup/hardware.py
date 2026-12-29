"""The check-up as real circuits for an IBM chip.

One test of a connection: many layers of (random single-qubit gate on each side, then a CNOT),
followed by the gates that undo all of it, then random bit flips. On a perfect chip we know
the answer in advance. The random gates turn any kind of error into something close to the
random errors our formula assumes. The random flips make 0 and 1 equally likely as the right
answer, so it does not matter if the chip misreads 1 more often than 0.
"""

from dataclasses import dataclass, field

import numpy as np
from qiskit import ClassicalRegister, QuantumCircuit, transpile
from qiskit.quantum_info import Clifford

from .model import guess_readout, update
from .planner import full_screen


@dataclass
class Plan:
    links: tuple  # every connection we test
    batches: tuple  # which connections run together
    length: int  # CNOT layers per test, before undoing
    rounds: int  # how many different random versions
    shots: int  # shots per circuit
    circuits: list = field(default_factory=list, repr=False)
    tests: list = field(default_factory=list)  # one dict per circuit, see below


def _random_turns(qc, qubit, rng):
    """One of many single-qubit gates that map 0/1 and + /- states onto each other."""
    for _ in range(3):
        for _ in range(rng.integers(4)):
            qc.s(qubit)
        if rng.integers(2):
            qc.h(qubit)


def one_test(length, rng):
    """Returns (two-qubit circuit, number of CNOTs in it, expected bits)."""
    qc = QuantumCircuit(2)
    for _ in range(length):
        _random_turns(qc, 0, rng)
        _random_turns(qc, 1, rng)
        qc.cx(0, 1)
        qc.barrier()  # stops the compiler from cancelling neighbouring CNOTs
    # The undo is itself short: any two-qubit circuit of these gates needs at most 3 CNOTs.
    plain = QuantumCircuit(2)
    for item in qc.data:
        if item.operation.name != "barrier":
            plain.append(item)
    qc.compose(Clifford(plain).adjoint().to_circuit(), inplace=True)
    expected = [int(b) for b in rng.integers(0, 2, 2)]
    for q in (0, 1):
        if expected[q]:
            qc.x(q)
    ops = qc.count_ops()
    return qc, ops.get("cx", 0) + 3 * ops.get("swap", 0), expected


def make_plan(num_qubits, links, length, rounds=8, shots=25, seed=0):
    """Circuits on physical qubits: every batch and one reference circuit, `rounds` times.

    plan.tests[i] = {"links": connections in circuit i, "cnots": per connection,
                     "qubits": measured qubits, "expected": the right answer for each}.
    A reference circuit has no connections: it only prepares random bits and measures them.
    """
    rng = np.random.default_rng(seed)
    links = tuple(links)
    plan = Plan(links, full_screen(links), length, rounds, shots)
    everyone = sorted({q for link in links for q in link})
    for _ in range(rounds):
        for batch in (*plan.batches, ()):
            qubits = [q for i in batch for q in links[i]] or everyone
            qc = QuantumCircuit(num_qubits)
            qc.add_register(ClassicalRegister(len(qubits), "c"))
            cnots, expected = [], []
            for i in batch:
                piece, count, bits = one_test(length, rng)
                qc.compose(piece, qubits=list(links[i]), inplace=True)
                cnots.append(count)
                expected += bits
            if not batch:
                expected = [int(b) for b in rng.integers(0, 2, len(qubits))]
                for q, bit in zip(qubits, expected):
                    if bit:
                        qc.x(q)
            qc.barrier(qubits)
            qc.measure(qubits, range(len(qubits)))
            plan.circuits.append(qc)
            plan.tests.append({"links": list(batch), "cnots": cnots, "qubits": qubits, "expected": expected})
    return plan


def compile_for(backend, circuits):
    """Rewrite into the chip's own gates. Qubits stay where we put them and nothing is rerouted."""
    return transpile(circuits, backend, initial_layout=list(range(backend.num_qubits)),
                     routing_method="none", optimization_level=1, seed_transpiler=0)


def count_right(test, bits):
    """bits[shot, k] = measured value of test["qubits"][k]. Returns plain numbers to save.

    For a batch: right answers per connection (both qubits right). For a reference circuit:
    wrong answers per qubit.
    """
    ok = bits == np.array(test["expected"], dtype=bool)
    if test["links"]:
        return [int(x) for x in (ok[:, 0::2] & ok[:, 1::2]).sum(axis=0)]
    return [int(x) for x in (~ok).sum(axis=0)]


def analyse(links, tests, counts, shots, start, old_readout):
    """Bayes' rule on the counts. Returns (belief per connection, misread chance per qubit)."""
    wrong, seen = np.zeros(len(old_readout)), np.zeros(len(old_readout))
    for test, count in zip(tests, counts):
        if not test["links"]:
            wrong[test["qubits"]] += count
            seen[test["qubits"]] += shots
    readout = guess_readout(np.asarray(old_readout), wrong, seen)
    first, second = np.array(links).T
    both = (1 - readout[first]) * (1 - readout[second])
    belief = start
    for test, count in zip(tests, counts):
        if test["links"]:
            right, tried, cnots = (np.zeros(len(links)) for _ in range(3))
            right[test["links"]] = count
            tried[test["links"]] = shots
            cnots[test["links"]] = test["cnots"]
            belief = update(belief, right, tried, cnots[:, None], both)
    return belief, readout
