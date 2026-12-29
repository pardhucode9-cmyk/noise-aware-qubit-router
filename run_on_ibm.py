"""Run the chip check-up on a real IBM quantum computer, or rehearse it offline.

    python run_on_ibm.py --rehearse              full practice run on a simulated chip, no account
    python run_on_ibm.py --save-account          store your IBM key on this computer (asks for it)
    python run_on_ibm.py --submit                show the cost, ask, then send ONE job
    python run_on_ibm.py --fetch JOB_ID          collect the result later and compare with IBM's numbers

Nothing is sent without --submit and typing "yes". IBM stops the job if it uses more than
--max-seconds of quantum time.
"""

import argparse
import getpass
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from checkup.hardware import analyse, compile_for, count_right, make_plan
from checkup.model import GRID, History, average_error, chance_bad, histories, starting_belief, test_length

OUT = Path(__file__).parent / "results-ibm"
REHEARSAL = "fez"


def errors_from(properties, links):
    """(error rate per connection, misread chance per qubit) from an IBM calibration record."""
    found = {}
    for gate in properties.gates:
        if len(gate.qubits) == 2 and gate.gate in ("cz", "ecr", "cx"):
            for p in gate.parameters:
                if p.name == "gate_error":
                    found.setdefault(tuple(sorted(gate.qubits)), []).append(p.value)
    link_errors = [1.25 * float(np.mean(found.get(link, [1.0]))) for link in links]
    readout = [float(next((p.value for p in q if p.name == "readout_error"), 0.5)) for q in properties.qubits]
    return np.clip(link_errors, GRID[0], GRID[-1]), np.clip(readout, 0, 0.5)


def links_of(backend):
    gate = next(g for g in ("cz", "ecr", "cx") if g in backend.target.operation_names)
    return tuple(sorted({tuple(sorted(pair)) for pair in backend.target[gate]}))


def prepare(backend, chip, args):
    plan = make_plan(backend.num_qubits, chip.links, test_length(chip.threshold), args.rounds, args.shots, args.seed)
    print(f"{chip.machine}: {len(chip.links)} connections in {len(plan.batches)} parallel batches, "
          f"{plan.length} CNOT layers per test")
    print(f"{len(plan.circuits)} circuits x {args.shots} shots = {len(plan.circuits) * args.shots} shots")
    return plan, compile_for(backend, plan.circuits)


def record(chip, plan, used_old, **extra):
    """Everything needed to analyse the job later, without the circuits. Holds no account details."""
    return {
        "machine": chip.machine, "old_date": chip.old_date, "new_date": chip.new_date,
        "used_old_data": used_old, "links": [list(x) for x in chip.links],
        "ibm_old": chip.old.tolist(), "ibm_new": chip.new.tolist(),
        "ibm_old_readout": chip.old_readout.tolist(), "ibm_new_readout": chip.new_readout.tolist(),
        "length": plan.length, "rounds": plan.rounds, "shots": plan.shots, "tests": plan.tests, **extra,
    }


def read_counts(result, tests):
    return [count_right(t, r.data.c.to_bool_array(order="little")) for t, r in zip(tests, result)]


def report(saved):
    from scipy.stats import spearmanr

    links = tuple(tuple(x) for x in saved["links"])
    chip = History(saved["machine"], saved["old_date"], saved["new_date"], links,
                   *(np.array(saved[k]) for k in ("ibm_old", "ibm_new", "ibm_old_readout", "ibm_new_readout")))
    start = starting_belief(chip, saved["used_old_data"])
    belief, readout = analyse(links, saved["tests"], saved["counts"], saved["shots"], start, chip.old_readout)
    bad = chance_bad(belief, chip.threshold) > 0.5
    ours = average_error(belief)
    print(f"\nA connection counts as bad above {chip.threshold:.1%} error (3 x the old median).")
    print(f"  check-up says bad: {bad.sum()}   IBM's numbers say bad: {chip.bad.sum()}   both: {(bad & chip.bad).sum()}")
    print(f"  only the check-up: {(bad & ~chip.bad).sum()}   only IBM: {(~bad & chip.bad).sum()}")
    print(f"  same order from best to worst? rank correlation {spearmanr(ours, chip.new)[0]:.2f} (1 = identical)")
    print(f"  measurement errors: rank correlation {spearmanr(readout, chip.new_readout)[0]:.2f}")
    print("  worst connections by check-up (ours / IBM): " + ", ".join(
        f"{a}-{b} {ours[i]:.0%}/{chip.new[i]:.0%}" for i in np.argsort(-ours)[:8] for a, b in [links[i]]))
    print("IBM's numbers are a comparison, not the truth: they were measured at another time and in another way.")
    return bad, chip


def rehearse(args):
    """The same steps as a real run, with a simulated chip that has real IBM error rates."""
    import warnings

    from qiskit_aer import AerSimulator
    from qiskit_aer.noise import NoiseModel, depolarizing_error
    from qiskit_ibm_runtime import SamplerV2
    from qiskit_ibm_runtime.fake_provider import FakeProviderForBackendV2

    warnings.simplefilter("ignore")
    chip = next(h for h in histories() if h.machine == REHEARSAL)
    backend = FakeProviderForBackendV2().backend(f"fake_{REHEARSAL}")
    plan, ready = prepare(backend, chip, args)
    noise = NoiseModel(basis_gates=["rz", "sx", "x", "cz"])
    for (a, b), e in zip(chip.links, chip.new):
        for pair in ([a, b], [b, a]):
            noise.add_quantum_error(depolarizing_error(16 / 15 * e, 2), "cz", pair)
    for q, r in enumerate(chip.new_readout):
        noise.add_readout_error([[1 - r, r], [r, 1 - r]], [q])
    # Qubits only ever interact in pairs, which this simulation method handles well.
    simulator = AerSimulator(method="matrix_product_state", noise_model=noise, seed_simulator=args.seed)
    print("simulating...", flush=True)
    result = SamplerV2(mode=simulator).run(ready, shots=args.shots).result()
    saved = record(chip, plan, True, counts=read_counts(result, plan.tests))
    return report(saved)


def service():
    from qiskit_ibm_runtime import QiskitRuntimeService

    return QiskitRuntimeService()


def submit(args):
    from qiskit_ibm_runtime import SamplerV2

    account = service()
    backend = (account.backend(args.backend) if args.backend
               else account.least_busy(operational=True, simulator=False, min_num_qubits=100))
    links, now = links_of(backend), datetime.now(timezone.utc)
    current = backend.properties()
    new, new_readout = errors_from(current, links)
    try:
        past = backend.properties(datetime=now - timedelta(days=args.old_days))
        old, old_readout = errors_from(past, links)
        old_date, used_old = str(past.last_update_date)[:10], True
    except Exception as problem:  # not every plan or chip offers old records
        print(f"No older calibration available ({type(problem).__name__}), so starting without old data.")
        old, old_readout = new, np.full(len(new_readout), float(np.median(new_readout)))
        old_date, used_old = str(current.last_update_date)[:10], False
    chip = History(backend.name, old_date, str(current.last_update_date)[:10], links, old, new, old_readout, new_readout)
    plan, ready = prepare(backend, chip, args)
    print(f"IBM will stop the job after {args.max_seconds} s of quantum time. Free accounts have a small monthly limit.")
    if input(f"Send this job to {backend.name}? Type yes: ").strip().lower() != "yes":
        print("Nothing was sent.")
        return
    sampler = SamplerV2(mode=backend)
    sampler.options.max_execution_time = args.max_seconds
    job = sampler.run(ready, shots=args.shots)
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{job.job_id()}.json"
    path.write_text(json.dumps(record(chip, plan, used_old, submitted=now.isoformat())), encoding="utf-8")
    print(f"Sent. When it is done, run:\n  python run_on_ibm.py --fetch {job.job_id()}")


def fetch(args):
    path = OUT / f"{args.fetch}.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    if "counts" not in saved:
        job = service().job(args.fetch)
        if str(job.status()) != "DONE":
            print(f"Job status: {job.status()}. Try again later.")
            return
        saved["counts"] = read_counts(job.result(), saved["tests"])
        saved["quantum_seconds"] = job.usage()
        path.write_text(json.dumps(saved), encoding="utf-8")
    print(f"{saved['machine']}, quantum time used: {saved.get('quantum_seconds')} s")
    report(saved)


def save_account():
    from qiskit_ibm_runtime import QiskitRuntimeService

    key = getpass.getpass("Paste your IBM Quantum API key (it stays hidden): ").strip()
    QiskitRuntimeService.save_account(token=key, channel="ibm_quantum_platform", plans_preference=["open"],
                                      overwrite=True, set_as_default=True)
    print("Saved in your home folder by Qiskit, outside this project. Do not copy that file into the project.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--rehearse", action="store_true")
    what.add_argument("--save-account", action="store_true")
    what.add_argument("--submit", action="store_true")
    what.add_argument("--fetch", metavar="JOB_ID")
    parser.add_argument("--backend", help="chip name, default: the least busy one you can use")
    parser.add_argument("--rounds", type=int, default=8, help="random versions of each batch")
    parser.add_argument("--shots", type=int, default=25, help="shots per circuit")
    parser.add_argument("--old-days", type=int, default=30, help="age of the old calibration")
    parser.add_argument("--max-seconds", type=int, default=60, help="hard limit on quantum time")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    if args.rehearse:
        return rehearse(args)
    if args.save_account:
        return save_account()
    return submit(args) if args.submit else fetch(args)


if __name__ == "__main__":
    main()
