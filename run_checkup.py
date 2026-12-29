"""Chip check-up prototype: how few test runs find a chip's bad connections?

    python run_checkup.py                 everything
    python run_checkup.py --report-only   rebuild the tables and chart from the saved CSVs

Uses IBM error data for 9 real chips at two dates. The tests themselves are simulated.
"""

import argparse
import csv
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from checkup.model import average_error, histories
from checkup.report import write_report
from checkup.strategies import MEASUREMENT, STRATEGIES, run, score
from qrouter.chips import Chip
from qrouter.circuits import make_circuit
from qrouter.cpsat import route_cpsat
from qrouter.simulate import fidelity, ideal_output, noisy_output

OUT = Path(__file__).parent / "results-checkup"
BUDGETS = (0, 40, 80, 160, 320, 640, 1280)
REPEATS = 10
PATCHES = 6  # per chip, for the routing test
ROUTE_BUDGET = 160


def find_bad(task):
    index, strategy, measurement, repeat = task
    chip = histories()[index]
    beliefs = run(chip, strategy, BUDGETS, 1000 * index + repeat, measurement)
    return [{"machine": chip.machine, "months": chip.months, "strategy": strategy,
             "measurement": measurement, "repeat": repeat,
             "shots": b, **score(chip, belief)} for b, belief in beliefs.items()]


def patch_with_a_bad_link(chip, seed):
    """Six connected qubits, at least one bad connection inside, found by random growth."""
    rng = np.random.default_rng(seed)
    near = {}
    for a, b in chip.links:
        near.setdefault(a, set()).add(b)
        near.setdefault(b, set()).add(a)
    a, b = chip.links[rng.choice(np.flatnonzero(chip.bad))]
    chosen = {a, b}
    while len(chosen) < 6:
        chosen.add(int(rng.choice(sorted(set().union(*(near[q] for q in chosen)) - chosen))))
    return sorted(chosen)


def route(chip, qubits, errors, name):
    new = {q: i for i, q in enumerate(qubits)}
    return Chip(name, 6, {(new[a], new[b]): float(e) for (a, b), e in zip(chip.links, errors) if a in new and b in new})


def routing_test():
    """Does a quick check-up help the router? Route with what we believe, run on what is true."""
    rows = []
    for index, chip in enumerate(histories()):
        known = {
            "old data only": chip.old,
            **{
                f"check-up, {ROUTE_BUDGET} shots, {short}": average_error(
                    run(chip, "screen+old", (ROUTE_BUDGET,), 7000 + index, measurement)[ROUTE_BUDGET]
                )
                for measurement, short in (("perfect", "perfect measurement"), ("ignored", "measurement errors ignored"),
                                           ("reference", "with reference batch"))
            },
            "perfect knowledge": chip.new,
        }
        for case in range(PATCHES):
            seed = 9000 + 100 * index + case
            qubits = patch_with_a_bad_link(chip, seed)
            circuit = make_circuit("qft", 4, seed)
            truth, ideal = route(chip, qubits, chip.new, "truth"), ideal_output(circuit)
            fewest = route_cpsat(circuit, truth, "swaps", 5)
            row = {"machine": chip.machine, "case": case, "seed": seed,
                   "fewest SWAPs": fidelity(ideal, noisy_output(fewest, truth))}
            for name, errors in known.items():
                routed = route_cpsat(circuit, route(chip, qubits, errors, name), "noise", 5)
                row[name] = fidelity(ideal, noisy_output(routed, truth))
            rows.append(row)
        print(f"routing on {chip.machine} done", flush=True)
    return rows


def save(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0])
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    if not args.report_only:
        tasks = [(i, s, m, r) for i in range(len(histories())) for s in STRATEGIES for m in MEASUREMENT
                 for r in range(REPEATS)]
        with ProcessPoolExecutor(os.cpu_count()) as pool:
            save([row for rows in pool.map(find_bad, tasks) for row in rows], OUT / "detection.csv")
        print("detection done", flush=True)
        save(routing_test(), OUT / "routing.csv")
    write_report(OUT, Path(__file__).parent / "checkup" / "README.md")
    print((OUT / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
