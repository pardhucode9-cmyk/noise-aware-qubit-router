"""The same comparison on patches of real IBM chips (saved error rates, simulated runs).

    python run_real_chips.py                 everything, about 10 minutes
    python run_real_chips.py --report-only   rewrite the summary from the saved CSV
"""

import argparse
import csv
import time
from pathlib import Path

from qrouter.circuits import make_circuit
from qrouter.compare import compare
from qrouter.ibm_chips import MACHINES, patch
from qrouter.report import write_real_report

HERE = Path(__file__).parent
CIRCUITS = [("ghz", 5), ("qft", 4), ("random", 5)]
SIZE, LIMIT = 6, 10
FIELDS = [
    "setting", "machine", "chip_qubits", "family", "circuit_qubits", "mode", "case", "chip_seed",
    "circuit_seed", "patch", "lowest_error", "highest_error", "router", "swaps", "cnots",
    "estimated_success", "fidelity", "status", "global_optimal", "seconds", "initial", "final",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", type=int, default=30)
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--out", default="results-real")
    args = parser.parse_args()
    folder = HERE / args.out
    folder.mkdir(exist_ok=True)
    if not args.report_only:
        began, index = time.perf_counter(), 0
        with open(folder / "results.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, FIELDS)
            writer.writeheader()
            for machine in MACHINES:
                for family, n in CIRCUITS:
                    index += 1
                    for case in range(args.cases):
                        seed = 100_000 + 1000 * index + case
                        chip, qubits = patch(machine, SIZE, seed)
                        circuit = make_circuit(family, n, seed + 500)
                        info = {
                            "setting": f"{family}{n} on {machine.removeprefix('fake_')}",
                            "machine": machine, "chip_qubits": SIZE, "family": family,
                            "circuit_qubits": n, "mode": "whole", "case": case, "chip_seed": seed,
                            "circuit_seed": seed + 500, "patch": " ".join(map(str, qubits)),
                            "lowest_error": min(chip.errors.values()),
                            "highest_error": max(chip.errors.values()),
                        }
                        for routed, measured in compare(circuit, chip, LIMIT, seed=case):
                            writer.writerow({**info, **measured,
                                             "initial": " ".join(map(str, routed.initial)),
                                             "final": " ".join(map(str, routed.final))})
                        f.flush()
                    print(f"{info['setting']} done ({time.perf_counter() - began:.0f} s)", flush=True)
    write_real_report(folder, HERE / "README.md" if args.out == "results-real" else None)
    print(f"Saved results.csv, summary.csv, summary.md and chart_gain.png in {folder}")


if __name__ == "__main__":
    main()
