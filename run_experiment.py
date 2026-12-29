"""Step 9: the whole experiment in one command.

    python run_experiment.py                 everything: CSV, charts, summary, README section
    python run_experiment.py --quick         2 cases per setting into results-quick, to try it out
    python run_experiment.py --report-only   redraw from the saved CSV
    python run_experiment.py --resume        carry on after an interruption
"""

import argparse
import csv
import time
from pathlib import Path

from qrouter.chips import make_chip
from qrouter.circuits import make_circuit
from qrouter.compare import compare
from qrouter.report import write_report

HERE = Path(__file__).parent
LAYOUTS = ("line", "ring", "grid")
# (circuit, circuit qubits, chip qubits, mode, seconds allowed per solver run)
SMALL = [("ghz", 5, 6, "whole", 10), ("qft", 4, 6, "whole", 10), ("random", 5, 6, "whole", 10)]
LARGE = [("qft", 6, 8, "windowed", 6), ("random", 7, 8, "windowed", 6)]
FIELDS = [
    "setting", "layout", "chip_qubits", "family", "circuit_qubits", "mode", "case", "chip_seed",
    "circuit_seed", "router", "swaps", "cnots", "estimated_success", "fidelity", "status",
    "global_optimal", "seconds", "initial", "final",
]


def cases(count):
    index = 0
    for family, n, m, mode, limit in SMALL + LARGE:
        for layout in LAYOUTS:
            index += 1
            for case in range(count):
                # Every case in the experiment gets its own chip and circuit. Reusing seeds
                # across settings would make the settings copies of each other's luck.
                seed = 1000 * index + case
                yield {
                    "setting": f"{family}{n} on {layout}{m}", "layout": layout, "chip_qubits": m,
                    "family": family, "circuit_qubits": n, "mode": mode, "case": case,
                    "chip_seed": seed, "circuit_seed": seed + 500,
                }, limit


def run(path, count, resume):
    done = set()
    if resume and path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            old = list(csv.DictReader(f))
        for r in old:
            done.add((r["setting"], int(r["case"])))
    todo = list(cases(count))
    began = time.perf_counter()
    with open(path, "a" if done else "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        if not done:
            writer.writeheader()
        for i, (info, limit) in enumerate(todo, 1):
            if (info["setting"], info["case"]) in done:
                continue
            chip = make_chip(info["layout"], info["chip_qubits"], info["chip_seed"])
            circuit = make_circuit(info["family"], info["circuit_qubits"], info["circuit_seed"])
            results = compare(circuit, chip, limit, info["mode"] == "windowed", seed=info["case"])
            for routed, measured in results:  # all four at once, so a case is never half written
                writer.writerow({
                    **info, **measured,
                    "initial": " ".join(map(str, routed.initial)),
                    "final": " ".join(map(str, routed.final)),
                })
            f.flush()
            print(f"[{i}/{len(todo)}] {info['setting']} case {info['case']}  "
                  f"({time.perf_counter() - began:.0f} s)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", type=int, default=30, help="cases per setting (default 30)")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    folder = HERE / ("results-quick" if args.quick else "results")
    folder.mkdir(exist_ok=True)
    if not args.report_only:
        run(folder / "results.csv", 2 if args.quick else args.cases, args.resume)
    write_report(folder, None if args.quick else HERE / "README.md")
    print(f"Saved results.csv, summary.csv, summary.md and 3 charts in {folder}")


if __name__ == "__main__":
    main()
