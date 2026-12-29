"""Step 10: route one circuit on one chip with every router and show the answers.

    python demo.py --circuit qft --qubits 4 --chip grid --size 6 --seed 1
    python demo.py --circuit random --qubits 5 --chip-file examples/my_chip.json
    python demo.py --qasm my_circuit.qasm --chip ring --size 6
"""

import argparse

from qiskit import qasm2

from qrouter.chips import load_chip, make_chip
from qrouter.circuits import FAMILIES, make_circuit, to_basic_gates
from qrouter.compare import LABELS, compare

MEANING = {
    "HEURISTIC": "quick rule, no proof",
    "OPTIMAL": "proven best within the SWAP-layer limit",
    "FEASIBLE": "time ran out, best found so far",
    "WINDOWED": "solved a few layers at a time, not proven",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--circuit", choices=FAMILIES, default="qft")
    parser.add_argument("--qubits", type=int, default=4, help="4 to 7")
    parser.add_argument("--qasm", help="OpenQASM 2 file to use instead of --circuit")
    parser.add_argument("--chip", choices=("line", "ring", "grid"), default="grid")
    parser.add_argument("--size", type=int, default=6, help="5 to 9 (a grid needs 6, 8 or 9)")
    parser.add_argument("--chip-file", help="JSON chip to use instead of --chip")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--time-limit", type=float, default=10, help="seconds per solver run")
    parser.add_argument("--windowed", action="store_true", help="use the faster solver without proof")
    args = parser.parse_args()

    try:
        chip = load_chip(args.chip_file) if args.chip_file else make_chip(args.chip, args.size, args.seed)
        if args.qasm:
            circuit = qasm2.load(args.qasm, custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
            circuit = to_basic_gates(circuit.remove_final_measurements(inplace=False))
        else:
            circuit = make_circuit(args.circuit, args.qubits, args.seed)
        if circuit.num_qubits > chip.num_qubits:
            raise ValueError(f"{circuit.num_qubits} circuit qubits do not fit on {chip.num_qubits} chip qubits")
    except (ValueError, OSError, KeyError, qasm2.QASM2ParseError) as problem:
        parser.error(str(problem))

    print(f"Circuit: {circuit.num_qubits} qubits, {circuit.count_ops().get('cx', 0)} CNOTs")
    print(f"Chip {chip.name}: " + ", ".join(f"{a}-{b} {100 * e:.1f}%" for (a, b), e in sorted(chip.errors.items())))
    results = compare(circuit, chip, args.time_limit, args.windowed, args.seed)
    for routed, m in results:
        print(f"\n{LABELS[routed.router]}  ({MEANING[routed.status]}, {routed.seconds:.3f} s)")
        print("  placement  " + ", ".join(f"q{q} on {p}" for q, p in enumerate(routed.initial)))
        print(f"  SWAPs      {m['swaps']}: " + (" ".join(f"{a}-{b}" for a, b in routed.swaps) or "none"))
        print(f"  estimated success {m['estimated_success']:.3f}   simulated fidelity {m['fidelity']:.3f}")
    top = max(m["fidelity"] for _, m in results)
    print("\nHighest fidelity: " + ", ".join(LABELS[r.router] for r, m in results if m["fidelity"] >= top - 0.001))


if __name__ == "__main__":
    main()
