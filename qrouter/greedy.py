"""Step 3: greedy router, the baseline.

Logical qubit i starts on physical qubit i. Gates are taken in order. If a CNOT's two
qubits are not neighbours, move the first one along the shortest path until they are.
It never looks ahead and never looks at error rates.
"""

import time

from .circuits import gate_list
from .routed import Builder


def route_greedy(circuit, chip, initial=None):
    if circuit.num_qubits > chip.num_qubits:
        raise ValueError("circuit has more qubits than the chip")
    start = time.perf_counter()
    out = Builder(chip, range(circuit.num_qubits) if initial is None else initial)
    for operation, qubits in gate_list(circuit):
        if len(qubits) == 2:
            path = chip.shortest_path(out.where[qubits[0]], out.where[qubits[1]])
            for a, b in zip(path[:-2], path[1:-1]):  # stop one hop short of the target
                out.swap(a, b)
        out.gate(operation, qubits)
    return out.finish("greedy", seconds=time.perf_counter() - start)
