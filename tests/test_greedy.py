from qiskit import QuantumCircuit

from qrouter.chips import make_chip
from qrouter.greedy import route_greedy


def test_no_swaps_when_already_connected():
    qc = QuantumCircuit(3)
    qc.cx(0, 1)
    qc.cx(1, 2)
    routed = route_greedy(qc, make_chip("line", 5, 0))
    assert routed.swaps == [] and routed.final == [0, 1, 2]


def test_swaps_along_the_shortest_path():
    qc = QuantumCircuit(4)
    qc.cx(0, 3)
    routed = route_greedy(qc, make_chip("line", 5, 0))
    assert routed.swaps == [(0, 1), (1, 2)]
    assert routed.initial == [0, 1, 2, 3]
    assert routed.final == [2, 0, 1, 3]  # 0 moved right, 1 and 2 each shifted left


def test_uses_the_short_way_round_a_ring():
    qc = QuantumCircuit(5)
    qc.cx(0, 4)
    assert route_greedy(qc, make_chip("ring", 5, 0)).swaps == []
