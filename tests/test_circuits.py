import pytest
from qiskit.quantum_info import Statevector

from qrouter.circuits import FAMILIES, ghz, make_circuit, qft


@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("n", range(4, 8))
def test_only_u_and_cx(family, n):
    circuit = make_circuit(family, n, seed=1)
    assert circuit.num_qubits == n
    assert set(circuit.count_ops()) == {"u", "cx"}
    assert circuit == make_circuit(family, n, seed=1)


def test_ghz_output():
    p = Statevector(ghz(5)).probabilities_dict()
    assert p["00000"] == pytest.approx(0.5) and p["11111"] == pytest.approx(0.5)


@pytest.mark.parametrize("n,value", [(4, v) for v in range(16)] + [(7, 0), (7, 77), (7, 127)])
def test_qft_gives_one_bit_string(n, value):
    p = Statevector(qft(n, value)).probabilities_dict()
    # Qiskit prints qubit n-1 first, and that qubit holds bit 0, so the text is `value` reversed.
    assert p[format(value, f"0{n}b")[::-1]] == pytest.approx(1)


def test_random_seeds_differ():
    assert make_circuit("random", 5, 1) != make_circuit("random", 5, 2)


def test_size_limits():
    with pytest.raises(ValueError):
        make_circuit("ghz", 8, 0)
