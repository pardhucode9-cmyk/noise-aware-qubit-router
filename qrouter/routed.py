"""The answer format shared by every router."""

import math
from dataclasses import dataclass

from qiskit import QuantumCircuit

CNOTS_PER_SWAP = 3


@dataclass
class Routed:
    router: str
    initial: list  # initial[logical qubit] = physical qubit it starts on
    final: list  # final[logical qubit] = physical qubit it ends on
    circuit: QuantumCircuit  # on physical qubits, gates u / cx / swap
    status: str = "HEURISTIC"  # or OPTIMAL / FEASIBLE / WINDOWED for the solver routers
    global_optimal: bool = False  # see cpsat.py: proven best for any number of SWAPs
    seconds: float = 0.0

    @property
    def swaps(self):
        """Physical pairs that were swapped, in order."""
        return [
            tuple(sorted(self.circuit.find_bit(q).index for q in item.qubits))
            for item in self.circuit.data
            if item.operation.name == "swap"
        ]

    def with_cnot_swaps(self):
        """Same circuit with each SWAP written as the three CNOTs the chip really runs."""
        out = QuantumCircuit(self.circuit.num_qubits)
        for item in self.circuit.data:
            qubits = [self.circuit.find_bit(q).index for q in item.qubits]
            if item.operation.name == "swap":
                a, b = qubits
                out.cx(a, b)
                out.cx(b, a)
                out.cx(a, b)
            else:
                out.append(item.operation, qubits)
        return out


class Builder:
    """Writes a routed circuit gate by gate while tracking where each logical qubit is."""

    def __init__(self, chip, initial):
        self.initial = list(initial)
        self.where = list(initial)
        self.circuit = QuantumCircuit(chip.num_qubits)

    def gate(self, operation, logical_qubits):
        self.circuit.append(operation, [self.where[q] for q in logical_qubits])

    def swap(self, a, b):
        self.circuit.swap(a, b)
        moved = {a: b, b: a}
        self.where = [moved.get(p, p) for p in self.where]

    def finish(self, router, **info):
        return Routed(router, self.initial, list(self.where), self.circuit, **info)


def estimated_success(routed, chip):
    """Product of (1 - error) over every CNOT, a SWAP counting as three.

    This is the chance that no two-qubit gate fails, if failures are independent.
    """
    log_success = 0.0
    for item in routed.circuit.data:
        if len(item.qubits) == 2:
            a, b = (routed.circuit.find_bit(q).index for q in item.qubits)
            times = CNOTS_PER_SWAP if item.operation.name == "swap" else 1
            log_success += times * math.log(1 - chip.error(a, b))
    return math.exp(log_success)
