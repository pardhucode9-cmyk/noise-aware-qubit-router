import numpy as np
import pytest
from qiskit import QuantumCircuit

from qrouter.chips import Chip, make_chip
from qrouter.circuits import FAMILIES, make_circuit
from qrouter.greedy import route_greedy
from qrouter.routed import estimated_success
from qrouter.simulate import fidelity, ideal_output, noisy_output


@pytest.mark.parametrize("family", FAMILIES)
def test_no_noise_gives_the_ideal_output(family):
    """Also proves the qubits are read from the right places after SWAPs."""
    chip = make_chip("line", 6, 0)
    perfect = Chip("perfect", 6, dict.fromkeys(chip.edges, 0.0))
    circuit = make_circuit(family, 5, 4)
    noisy = noisy_output(route_greedy(circuit, perfect), perfect)
    assert np.allclose(noisy, ideal_output(circuit), atol=1e-9)


def test_one_cnot_matches_hand_calculation():
    """CNOT on |00>. Of the 15 Pauli errors, only ZI, IZ and ZZ leave the bits alone, so the
    chance of reading 00 is 1 - e * 12/15."""
    e = 0.05
    chip = Chip("pair", 2, {(0, 1): e})
    qc = QuantumCircuit(2)
    qc.cx(0, 1)
    assert noisy_output(route_greedy(qc, chip), chip)[0] == pytest.approx(1 - e * 12 / 15)


def test_each_swap_gets_three_doses_of_noise():
    chip = Chip("line", 3, {(0, 1): 0.04, (1, 2): 0.01})
    qc = QuantumCircuit(3)
    qc.cx(0, 2)
    routed = route_greedy(qc, chip)
    assert routed.swaps == [(0, 1)]
    assert routed.with_cnot_swaps().count_ops() == {"cx": 4}
    assert estimated_success(routed, chip) == pytest.approx(0.96**3 * 0.99)


def test_success_estimate_is_a_floor_for_the_qft():
    """If no gate fails the QFT answer is right, so fidelity cannot be below the estimate."""
    chip, circuit = make_chip("grid", 6, 1), make_circuit("qft", 5, 1)
    routed = route_greedy(circuit, chip)
    measured = fidelity(ideal_output(circuit), noisy_output(routed, chip))
    assert estimated_success(routed, chip) <= measured < 1


def test_fidelity_ends():
    assert fidelity([0.5, 0.5], [0.5, 0.5]) == pytest.approx(1)
    assert fidelity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0)
