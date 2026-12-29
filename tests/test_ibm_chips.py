import pytest
from qiskit.quantum_info import SuperOp, average_gate_fidelity
from qiskit_aer.noise import depolarizing_error

from qrouter.ibm_chips import MACHINES, measured_errors, patch


def test_conversion_from_reported_infidelity():
    """An error rate e in our model has average gate infidelity 4/5 * e, so e = 5/4 * r."""
    e = 0.02
    infidelity = 1 - average_gate_fidelity(SuperOp(depolarizing_error(e * 16 / 15, 2)))
    assert 1.25 * infidelity == pytest.approx(e)


@pytest.mark.parametrize("machine", MACHINES)
def test_patches_are_real_pieces_of_the_machine(machine):
    errors = measured_errors(machine)
    assert len(errors) > 100 and max(errors.values()) < 0.625  # broken connections are gone
    for seed in range(20):
        chip, qubits = patch(machine, 6, seed)  # Chip refuses anything not connected
        assert len(set(qubits)) == 6
        for (a, b), e in chip.errors.items():
            assert errors[qubits[a], qubits[b]] == e
        assert patch(machine, 6, seed) == (chip, qubits)
