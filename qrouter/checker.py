"""Step 4: checker. Every router's output must pass before it is used.

It trusts nothing the router says except the circuit and the start/end positions, and it
tests those by matrix multiplication, not by repeating the router's own bookkeeping.
"""

import numpy as np
from qiskit.quantum_info import Operator


class RoutingError(Exception):
    pass


def _spread(num_logical, positions):
    """Index of each logical basis state once its bits sit on `positions` (unused qubits = 0)."""
    states = np.arange(2**num_logical)
    out = np.zeros_like(states)
    for logical, physical in enumerate(positions):
        out |= ((states >> logical) & 1) << physical
    return out


def check(original, routed, chip):
    """Raise RoutingError unless `routed` is a correct version of `original` on `chip`."""
    n, m = original.num_qubits, chip.num_qubits
    if routed.circuit.num_qubits != m:
        raise RoutingError("routed circuit does not have one wire per physical qubit")
    for name, positions in (("initial", routed.initial), ("final", routed.final)):
        if len(positions) != n or len(set(positions)) != n or not set(positions) <= set(range(m)):
            raise RoutingError(f"{name} positions {positions} are not {n} different qubits")

    # Rule 1: two-qubit gates only on real connections.
    for item in routed.circuit.data:
        qubits = [routed.circuit.find_bit(q).index for q in item.qubits]
        if len(qubits) == 2 and not chip.connected(*qubits):
            raise RoutingError(f"{item.operation.name} on {qubits}, which is not a connection")

    # Rule 2: the router may add SWAPs and nothing else.
    before, after = original.count_ops(), dict(routed.circuit.count_ops())
    after.pop("swap", None)
    if dict(before) != after:
        raise RoutingError(f"gates changed: {dict(before)} became {after}")

    # Rule 3: same effect on every input. Column i of a circuit's matrix is its output for
    # basis state i, so compare all columns. Matching columns cover superpositions as well.
    expected = np.zeros((2**m, 2**n), dtype=complex)
    expected[_spread(n, routed.final), :] = Operator(original).data
    actual = Operator(routed.circuit).data[:, _spread(n, routed.initial)]
    # |trace(E^dagger A)| reaches 2^n only if the two agree up to one overall phase,
    # and an overall phase can never be measured.
    overlap = abs(np.vdot(expected, actual)) / 2**n
    if abs(overlap - 1) > 1e-7:
        raise RoutingError(f"routed circuit does something different (overlap {overlap:.6f})")
