import pytest

from qrouter.checker import check
from qrouter.chips import make_chip
from qrouter.circuits import FAMILIES, make_circuit
from qrouter.sabre import route_sabre


@pytest.mark.parametrize("layout,m", [("line", 7), ("ring", 8), ("grid", 9)])
@pytest.mark.parametrize("family", FAMILIES)
@pytest.mark.parametrize("n", [4, 7])
def test_sabre_passes_checker_with_gates_unchanged(layout, m, family, n):
    circuit, chip = make_circuit(family, n, 3), make_chip(layout, m, 3)
    routed = route_sabre(circuit, chip, seed=3)
    check(circuit, routed, chip)  # also checks that only SWAPs were added
    assert routed.swaps == route_sabre(circuit, chip, seed=3).swaps
