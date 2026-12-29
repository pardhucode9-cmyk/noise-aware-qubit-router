"""Run all four routers on one circuit and chip, check each result, and measure it."""

from .checker import check
from .cpsat import route_cpsat, route_windowed
from .greedy import route_greedy
from .routed import CNOTS_PER_SWAP, estimated_success
from .sabre import route_sabre
from .simulate import fidelity, ideal_output, noisy_output

ROUTERS = ("greedy", "sabre", "cpsat-swaps", "cpsat-noise")
LABELS = {
    "greedy": "Greedy",
    "sabre": "SABRE",
    "cpsat-swaps": "Fewest SWAPs",
    "cpsat-noise": "Noise-aware",
}


def compare(circuit, chip, time_limit=10.0, windowed=False, seed=0):
    """Returns [(routed, measurements), ...] in ROUTERS order. Raises if any router is wrong."""
    solver = route_windowed if windowed else route_cpsat
    answers = [
        route_greedy(circuit, chip),
        route_sabre(circuit, chip, seed=seed),
        solver(circuit, chip, "swaps", time_limit, seed=seed),
        solver(circuit, chip, "noise", time_limit, seed=seed),
    ]
    ideal = ideal_output(circuit)
    results = []
    for routed in answers:
        check(circuit, routed, chip)
        swaps = len(routed.swaps)
        results.append(
            (
                routed,
                {
                    "router": routed.router,
                    "swaps": swaps,
                    "cnots": circuit.count_ops().get("cx", 0) + CNOTS_PER_SWAP * swaps,
                    "estimated_success": estimated_success(routed, chip),
                    "fidelity": fidelity(ideal, noisy_output(routed, chip)),
                    "status": routed.status,
                    "global_optimal": routed.global_optimal,
                    "seconds": routed.seconds,
                },
            )
        )
    return results
