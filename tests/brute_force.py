"""Slow but simple answer key: Dijkstra's shortest path over every reachable state.

State = (where each logical qubit is, which CNOTs have run). It shares no code with the
CP-SAT model and has no limit on SWAP layers, so agreement is real evidence.
"""

import heapq
from itertools import permutations

from qrouter.circuits import gate_list


def cheapest_cost(circuit, chip, swap_cost, cnot_cost):
    cnots = [q for _, q in gate_list(circuit) if len(q) == 2]
    needs = [
        {i for i in range(j) if set(cnots[i]) & set(cnots[j])} for j in range(len(cnots))
    ]
    start = [(p, frozenset()) for p in permutations(range(chip.num_qubits), circuit.num_qubits)]
    best = dict.fromkeys(start, 0)
    queue = [(0, i, s) for i, s in enumerate(start)]
    heapq.heapify(queue)
    count = len(queue)
    while queue:
        cost, _, state = heapq.heappop(queue)
        if cost > best[state]:
            continue
        where, done = state
        if len(done) == len(cnots):
            return cost
        moves = []
        for j, (a, b) in enumerate(cnots):
            if j not in done and needs[j] <= done and chip.connected(where[a], where[b]):
                edge = tuple(sorted((where[a], where[b])))
                moves.append((cost + cnot_cost[edge], (where, done | {j})))
        for x, y in chip.edges:
            other = {x: y, y: x}
            moves.append((cost + swap_cost[x, y], (tuple(other.get(p, p) for p in where), done)))
        for new_cost, new_state in moves:
            if new_cost < best.get(new_state, float("inf")):
                best[new_state] = new_cost
                count += 1
                heapq.heappush(queue, (new_cost, count, new_state))
