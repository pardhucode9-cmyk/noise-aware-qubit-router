"""Step 7: Qiskit's SABRE, as an outside comparison.

Only the SabreLayout pass runs. It picks a placement and inserts SWAPs, and nothing else in
Qiskit's compiler touches the circuit, so the original gates stay exactly as they were.
SABRE aims for few SWAPs and, used this way, is never told the error rates.
"""

import time

from qiskit.transpiler import CouplingMap, PassManager
from qiskit.transpiler.passes import SabreLayout

from .circuits import gate_list
from .routed import Builder

TRIALS = 20  # fixed, because Qiskit's default depends on how many CPUs the machine has


def route_sabre(circuit, chip, seed=0):
    began = time.perf_counter()
    both_ways = [pair for a, b in chip.edges for pair in ((a, b), (b, a))]
    sabre = SabreLayout(CouplingMap(both_ways), seed=seed, swap_trials=TRIALS, layout_trials=TRIALS)
    manager = PassManager([sabre])
    result = manager.run(circuit)
    layout = manager.property_set["layout"]
    # Copy into our own format. Builder follows the SWAPs, and the checker confirms the result.
    out = Builder(chip, [layout[q] for q in circuit.qubits])
    for operation, qubits in gate_list(result):
        if operation.name == "swap":
            out.swap(*qubits)
        else:
            out.circuit.append(operation, qubits)
    return out.finish("sabre", seconds=time.perf_counter() - began)
