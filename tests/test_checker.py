import dataclasses

import pytest
from qiskit import QuantumCircuit

from qrouter.checker import RoutingError, check
from qrouter.chips import make_chip
from qrouter.circuits import FAMILIES, make_circuit
from qrouter.greedy import route_greedy

CHIPS = [("line", 7), ("ring", 8), ("grid", 9)]


@pytest.mark.parametrize("layout,m", CHIPS)
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("n", [4, 7])
def test_greedy_passes(layout, m, family, n):
    circuit, chip = make_circuit(family, n, 2), make_chip(layout, m, 2)
    check(circuit, route_greedy(circuit, chip), chip)


@pytest.fixture
def good():
    circuit, chip = make_circuit("random", 4, 0), make_chip("line", 5, 0)
    routed = route_greedy(circuit, chip)
    assert routed.swaps
    return circuit, chip, routed


def rebuild(routed, change):
    """Copy the routed circuit with `change(index, item)` deciding what to keep."""
    out = QuantumCircuit(routed.circuit.num_qubits)
    for i, item in enumerate(routed.circuit.data):
        change(out, i, item)
    return dataclasses.replace(routed, circuit=out)


# The checker is only useful if it catches broken circuits, so break one in several ways.
def test_catches_wrong_final_positions(good):
    circuit, chip, routed = good
    swapped = [routed.final[1], routed.final[0], *routed.final[2:]]
    with pytest.raises(RoutingError, match="different"):
        check(circuit, dataclasses.replace(routed, final=swapped), chip)


def test_catches_missing_swap(good):
    circuit, chip, routed = good
    bad = rebuild(routed, lambda out, i, x: x.operation.name == "swap" or out.append(x))
    with pytest.raises(RoutingError):
        check(circuit, bad, chip)


def test_catches_missing_gate(good):
    circuit, chip, routed = good
    bad = rebuild(routed, lambda out, i, x: i == 0 or out.append(x))
    with pytest.raises(RoutingError, match="gates changed"):
        check(circuit, bad, chip)


def test_catches_flipped_cnot(good):
    circuit, chip, routed = good

    def flip(out, i, x):
        if x.operation.name == "cx":
            out.cx(x.qubits[1], x.qubits[0])
        else:
            out.append(x)

    with pytest.raises(RoutingError, match="different"):
        check(circuit, rebuild(routed, flip), chip)


def test_catches_gate_off_the_connections(good):
    circuit, _, routed = good
    with pytest.raises(RoutingError, match="not a connection"):
        off_line = make_chip("line", 5, 0)
        moved = QuantumCircuit(5)
        moved.cx(0, 4)
        check(circuit, dataclasses.replace(routed, circuit=moved), off_line)
