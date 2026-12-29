import math

import pytest
from brute_force import cheapest_cost
from qiskit import QuantumCircuit

from qrouter.checker import check
from qrouter.chips import Chip, make_chip
from qrouter.circuits import FAMILIES, make_circuit
from qrouter.cpsat import edge_costs, route_cpsat, route_windowed
from qrouter.greedy import route_greedy
from qrouter.routed import estimated_success

SMALL = [(l, s) for l in ("line", "ring") for s in range(3)]


def cost_of(routed, chip):
    """Integer cost of a routed circuit, recomputed from its gates."""
    costs, total = edge_costs(chip), 0
    for item in routed.circuit.data:
        if len(item.qubits) == 2:
            edge = tuple(sorted(routed.circuit.find_bit(q).index for q in item.qubits))
            total += costs[edge] * (3 if item.operation.name == "swap" else 1)
    return total


@pytest.mark.parametrize("family", ["qft", "random"])
@pytest.mark.parametrize("layout,seed", SMALL)
def test_fewest_swaps_matches_brute_force(layout, seed, family):
    chip, circuit = make_chip(layout, 5, seed), make_circuit(family, 4, seed)
    routed = route_cpsat(circuit, chip, "swaps", time_limit=120)
    check(circuit, routed, chip)
    assert routed.status == "OPTIMAL" and routed.global_optimal
    one, zero = dict.fromkeys(chip.edges, 1), dict.fromkeys(chip.edges, 0)
    assert len(routed.swaps) == cheapest_cost(circuit, chip, one, zero)


@pytest.mark.parametrize("family", ["qft", "random"])
@pytest.mark.parametrize("layout,seed", SMALL)
def test_noise_aware_matches_brute_force(layout, seed, family):
    chip, circuit = make_chip(layout, 5, seed), make_circuit(family, 4, seed)
    routed = route_cpsat(circuit, chip, "noise", time_limit=120)
    check(circuit, routed, chip)
    assert routed.status == "OPTIMAL"
    costs = edge_costs(chip)
    assert cost_of(routed, chip) == cheapest_cost(
        circuit, chip, {e: 3 * c for e, c in costs.items()}, costs
    )


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("goal", ["swaps", "noise"])
def test_grid_passes_checker_and_beats_greedy(family, goal):
    chip, circuit = make_chip("grid", 6, 5), make_circuit(family, 4, 5)
    routed, greedy = route_cpsat(circuit, chip, goal), route_greedy(circuit, chip)
    check(circuit, routed, chip)
    if goal == "swaps":
        assert len(routed.swaps) <= len(greedy.swaps)
    else:
        assert estimated_success(routed, chip) >= estimated_success(greedy, chip) - 1e-9


def test_noise_aware_accepts_more_swaps_to_dodge_a_bad_connection():
    """A ring whose good stretch is 4 qubits long. Noise-aware should stay on it."""
    good, bad = 0.005, 0.3
    chip = Chip("trap", 6, {(0, 1): good, (1, 2): good, (2, 3): good, (3, 4): bad, (4, 5): bad, (0, 5): bad})
    qc = QuantumCircuit(4)  # a 4-cycle: fits a line only with a SWAP
    for _ in range(2):
        for pair in ((0, 1), (1, 2), (2, 3), (3, 0)):
            qc.cx(*pair)
    fewest, aware = route_cpsat(qc, chip, "swaps"), route_cpsat(qc, chip, "noise")
    check(qc, aware, chip)
    assert estimated_success(aware, chip) >= estimated_success(fewest, chip)
    used = {tuple(sorted(aware.circuit.find_bit(q).index for q in i.qubits)) for i in aware.circuit.data}
    assert used <= {(0, 1), (1, 2), (2, 3)}


@pytest.mark.parametrize("goal", ["swaps", "noise"])
def test_windowed_is_valid_and_never_called_optimal(goal):
    chip, circuit = make_chip("grid", 9, 1), make_circuit("random", 7, 1)
    routed = route_windowed(circuit, chip, goal, time_limit=8)
    check(circuit, routed, chip)
    assert routed.status == "WINDOWED" and not routed.global_optimal


def test_circuits_without_cnots():
    qc = QuantumCircuit(4)
    qc.u(0.1, 0.2, 0.3, 2)
    chip = make_chip("line", 5, 0)
    for routed in (route_cpsat(qc, chip, "noise"), route_windowed(qc, chip, "swaps")):
        check(qc, routed, chip)
        assert routed.swaps == [] and math.isclose(estimated_success(routed, chip), 1)
