"""Steps 5 and 6: exact routing with CP-SAT. One model, two objectives.

Picture of time:

    block 0 | SWAP layer 0 | block 1 | SWAP layer 1 | block 2 | ...

Inside a block nobody moves, and any number of CNOTs can run. Between two blocks there is a
layer of SWAPs that do not share a qubit. The solver decides
    at[q][p][t]    is logical qubit q on physical qubit p during block t?
    swap[e][t]     is connection e swapped in layer t?
    run[g][e][t]   does CNOT group g run on connection e during block t?
This "transition-based" way of cutting time into blocks follows TB-OLSQ (Tan and Cong, 2020).

Single-qubit gates are left out: they run anywhere and carry no error in this project.

What OPTIMAL means here: the best possible answer among circuits that
  * keep the order of any two gates that share a qubit (no cancelling or reordering tricks),
  * only add SWAPs, and
  * use at most `layers` SWAP layers.
`global_optimal` is True when a counting argument shows more layers could not help either.
For the noise-aware goal, "best" is about the estimate product(1 - error), not the simulation.
"""

import math
import os
import time
from dataclasses import dataclass

from ortools.sat.python import cp_model
from qiskit import QuantumCircuit

from .circuits import gate_list
from .greedy import route_greedy
from .routed import CNOTS_PER_SWAP, Builder

SCALE = 1_000_000  # CP-SAT needs whole numbers, so -log(1 - error) is kept to 6 decimals
MIN_LAYERS = 3  # always leave room for a few SWAPs, even if greedy needed none
MAX_LAYERS = 6  # keeps the model small (4 already loses good answers at 5 qubits, 8 is slower)


@dataclass
class Group:
    """CNOTs in a row on the same two qubits. They can always share a block and a connection:
    if they were split, moving all of them to the better of the two places costs no more."""

    pair: tuple
    gates: list  # positions in the circuit's gate list


@dataclass
class Plan:
    placements: list  # placements[t][q] = physical qubit of q in block t
    swaps: list  # swaps[t] = connections swapped after block t
    block: list  # block[g] = block in which group g runs


def group_cnots(gates):
    groups, last = [], {}  # last[q] = most recent group touching logical qubit q
    for i, (_, qubits) in enumerate(gates):
        if len(qubits) == 2:
            a, b = qubits
            if a in last and last[a] is last.get(b):
                last[a].gates.append(i)
            else:
                last[a] = last[b] = Group((a, b), [i])
                groups.append(last[a])
    return groups


def edge_costs(chip):
    """-log(1 - error) as an integer. Adding these is the same as multiplying success chances."""
    return {e: round(-math.log(1 - chip.errors[e]) * SCALE) for e in chip.edges}


def greedy_plan(groups, chip, n, start):
    """Run the greedy router on the groups and pack its SWAPs into as few layers as possible."""
    qc = QuantumCircuit(n)
    for g in groups:
        qc.cx(*g.pair)
    routed = route_greedy(qc, chip, start)
    ready = [0] * chip.num_qubits  # first block in which each physical qubit is free
    layers, block = [], []
    for operation, (a, b) in gate_list(routed.circuit):
        t = max(ready[a], ready[b])
        if operation.name == "swap":
            if t == len(layers):
                layers.append([])
            layers[t].append(tuple(sorted((a, b))))
            t += 1
        else:
            block.append(t)
        ready[a] = ready[b] = t
    placements = [routed.initial]
    for layer in layers:
        moved = {**dict(layer), **{b: a for a, b in layer}}
        placements.append([moved.get(p, p) for p in placements[-1]])
    return Plan(placements, layers, block)


def solve(groups, chip, n, goal, start=None, time_limit=20.0, max_layers=MAX_LAYERS, seed=0):
    """Solve one model. `start` fixes the first placement (used by the windowed router).

    Returns (plan, status, global_optimal), with plan None if nothing was found in time.
    """
    hint = greedy_plan(groups, chip, n, start)
    greedy_swaps = sum(map(len, hint.swaps))
    layers = min(max(greedy_swaps, MIN_LAYERS), max(max_layers, len(hint.swaps) if start else 0))
    blocks = range(layers + 1)
    edges, costs = chip.edges, edge_costs(chip)
    model = cp_model.CpModel()

    at = [[[model.new_bool_var("") for _ in blocks] for _ in range(chip.num_qubits)] for _ in range(n)]
    swap = {e: [model.new_bool_var("") for _ in range(layers)] for e in edges}
    run = [{e: [model.new_bool_var("") for _ in blocks] for e in edges} for _ in groups]
    touching = {p: [e for e in edges if p in e] for p in range(chip.num_qubits)}

    # Each logical qubit is in one place; each place holds at most one logical qubit.
    for t in blocks:
        for q in range(n):
            model.add_exactly_one(at[q][p][t] for p in range(chip.num_qubits))
        for p in range(chip.num_qubits):
            model.add_at_most_one(at[q][p][t] for q in range(n))

    # SWAPs in one layer never share a qubit, and they move whatever sits on them.
    for t in range(layers):
        for p in range(chip.num_qubits):
            model.add_at_most_one(swap[e][t] for e in touching[p])
        for q in range(n):
            for p in range(chip.num_qubits):  # stays put unless a SWAP touches it
                model.add_bool_or(at[q][p][t].Not(), at[q][p][t + 1], *(swap[e][t] for e in touching[p]))
            for e in edges:
                for here, there in (e, e[::-1]):
                    model.add_implication(at[q][here][t], at[q][there][t + 1]).only_enforce_if(swap[e][t])
        # An empty layer makes two equal blocks, so push empty layers to the end.
        if t:
            model.add_bool_or(swap[e][t - 1] for e in edges).only_enforce_if(
                (used := model.new_bool_var(""))
            )
            for e in edges:
                model.add_implication(swap[e][t], used)

    # Each group runs once, on a connection that holds both its qubits.
    for g, group in enumerate(groups):
        model.add_exactly_one(run[g][e][t] for e in edges for t in blocks)
        for t in blocks:
            for q in group.pair:
                for e in edges:
                    model.add_bool_or(run[g][e][t].Not(), at[q][e[0]][t], at[q][e[1]][t])

    # Groups that share a qubit keep their order (the same block is fine).
    last = {}
    for g, group in enumerate(groups):
        for before in {last[q] for q in group.pair if q in last}:
            for t in blocks:  # if g has run by block t, `before` has too
                model.add(
                    sum(run[g][e][s] for e in edges for s in range(t + 1))
                    <= sum(run[before][e][s] for e in edges for s in range(t + 1))
                )
        last.update((q, g) for q in group.pair)

    if start is not None:
        for q in range(n):
            model.add(at[q][start[q]][0] == 1)
    elif goal == "swaps":
        # Flipping or turning the chip does not change the SWAP count, so qubit 0 only needs to
        # try one place per set of equivalent places. Not safe for the noise goal, because
        # equivalent places have different error rates.
        images = chip.symmetries()
        allowed = {min(s[p] for s in images) for p in range(chip.num_qubits)}
        for p in set(range(chip.num_qubits)) - allowed:
            model.add(at[0][p][0] == 0)
        turn = next(s for s in images if s[hint.placements[0][0]] in allowed)
        hint = Plan(
            [[turn[p] for p in placement] for placement in hint.placements],
            [[tuple(sorted((turn[a], turn[b]))) for a, b in layer] for layer in hint.swaps],
            hint.block,
        )

    num_swaps = sum(swap[e][t] for e in edges for t in range(layers))
    if goal == "swaps":
        model.minimize(num_swaps)
    elif goal == "noise":  # largest sum of log(1 - error) = smallest sum of -log(1 - error)
        model.minimize(
            sum(CNOTS_PER_SWAP * costs[e] * swap[e][t] for e in edges for t in range(layers))
            + sum(
                len(group.gates) * costs[e] * run[g][e][t]
                for g, group in enumerate(groups)
                for e in edges
                for t in blocks
            )
        )
    else:
        raise ValueError(f"unknown goal {goal!r}")

    _add_hint(model, hint, groups, at, swap, run, layers)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = os.cpu_count() or 1
    solver.parameters.random_seed = seed
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, solver.status_name(status), False

    plan = Plan(
        [[next(p for p in range(chip.num_qubits) if solver.value(at[q][p][t])) for q in range(n)] for t in blocks],
        [[e for e in edges if solver.value(swap[e][t])] for t in range(layers)],
        [next(t for t in blocks for e in edges if solver.value(run[g][e][t])) for g in range(len(groups))],
    )
    # Would more layers help? A better answer with k SWAPs fits in k layers (one each). So if
    # every better answer has at most `layers` SWAPs, the model already contained it.
    best = round(solver.objective_value)
    if goal == "swaps":
        most_swaps = best - 1
    else:
        cheapest = min(costs.values())
        gates_at_least = cheapest * sum(len(g.gates) for g in groups)
        most_swaps = (best - 1 - gates_at_least) // max(1, CNOTS_PER_SWAP * cheapest)
    proven = status == cp_model.OPTIMAL
    return plan, solver.status_name(status), proven and start is None and most_swaps <= layers


def _add_hint(model, hint, groups, at, swap, run, layers):
    """Tell CP-SAT about the greedy answer. If greedy used too many layers, hint what fits."""
    for t in range(layers + 1):
        placement = hint.placements[min(t, len(hint.placements) - 1)]
        for q, row in enumerate(at):
            for p, var in enumerate(row):
                model.add_hint(var[t], placement[q] == p)
    for e, row in swap.items():
        for t, var in enumerate(row):
            model.add_hint(var, t < len(hint.swaps) and e in hint.swaps[t])
    for g, group in enumerate(groups):
        spot = tuple(sorted(hint.placements[hint.block[g]][q] for q in group.pair))
        for e, row in run[g].items():
            for t, var in enumerate(row):
                model.add_hint(var, t == hint.block[g] and e == spot)


def write_circuit(circuit, chip, groups, plan):
    """Turn a plan back into gates. A gate goes out once its block is reached and every
    earlier gate on its qubits has gone out."""
    gates = gate_list(circuit)
    block = {i: plan.block[g] for g, group in enumerate(groups) for i in group.gates}
    out = Builder(chip, plan.placements[0])
    waiting = list(range(len(gates)))
    for t in range(len(plan.placements)):
        held, blocked = [], set()
        for i in waiting:
            operation, qubits = gates[i]
            if blocked.isdisjoint(qubits) and block.get(i, 0) <= t:
                out.gate(operation, qubits)
            else:
                held.append(i)
                blocked.update(qubits)
        waiting = held
        if not waiting:
            break  # any SWAP after the last gate would be pointless
        for e in plan.swaps[t]:
            out.swap(*e)
    return out


def route_cpsat(circuit, chip, goal, time_limit=20.0, max_layers=MAX_LAYERS, seed=0):
    """goal="swaps": fewest SWAPs. goal="noise": highest product of (1 - error)."""
    began = time.perf_counter()
    groups = group_cnots(gate_list(circuit))
    plan, status, proven = solve(
        groups, chip, circuit.num_qubits, goal, None, time_limit, max_layers, seed
    )
    if plan is None:
        return route_windowed(circuit, chip, goal, time_limit, seed=seed, began=began)
    out = write_circuit(circuit, chip, groups, plan)
    return out.finish(
        f"cpsat-{goal}", status=status, global_optimal=proven, seconds=time.perf_counter() - began
    )


def route_windowed(circuit, chip, goal, time_limit=20.0, depth=4, seed=0, began=None):
    """Solve `depth` layers of CNOT groups at a time, each window starting where the last ended.

    Much smaller models, but a window cannot see what comes later, so even if every window is
    solved perfectly the whole answer is NOT proven optimal. The status is always WINDOWED.
    """
    began = time.perf_counter() if began is None else began
    groups = group_cnots(gate_list(circuit))
    level, windows = {}, {}
    for g, group in enumerate(groups):
        here = max(level.get(q, 0) for q in group.pair)
        level.update((q, here + 1) for q in group.pair)
        windows.setdefault(here // depth, []).append(g)

    whole = Plan([], [], [0] * len(groups))
    place = None
    for _, members in sorted(windows.items()):
        part = [groups[g] for g in members]
        plan, status, _ = solve(
            part, chip, circuit.num_qubits, goal, place, time_limit / len(windows), seed=seed
        )
        if plan is None:  # out of time: fall back to greedy for this window
            plan = greedy_plan(part, chip, circuit.num_qubits, place)
        used = max(plan.block)  # drop anything after this window's last gate
        offset = max(0, len(whole.placements) - 1)
        for g, b in zip(members, plan.block):
            whole.block[g] = offset + b
        whole.placements = whole.placements[:-1] + plan.placements[: used + 1]
        whole.swaps += plan.swaps[:used]
        place = whole.placements[-1]
    if place is None:  # no CNOTs at all
        whole.placements = [list(range(circuit.num_qubits))]
    out = write_circuit(circuit, chip, groups, whole)
    return out.finish(f"cpsat-{goal}", status="WINDOWED", seconds=time.perf_counter() - began)
