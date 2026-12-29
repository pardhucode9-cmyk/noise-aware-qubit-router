"""Step 1: chips.

A chip is a graph. Nodes are physical qubits. Edges are the pairs that can run a
CNOT together. Every edge has an error rate: the chance that one CNOT on it goes wrong.
"""

import json
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np

MIN_ERROR, MAX_ERROR = 0.005, 0.05
GRID_SHAPES = {6: (2, 3), 8: (2, 4), 9: (3, 3)}  # 5 and 7 do not form a rectangle


@dataclass(frozen=True)
class Chip:
    name: str
    num_qubits: int
    errors: dict  # {(a, b): error rate} with a < b

    def __post_init__(self):
        for (a, b), error in self.errors.items():
            if not 0 <= a < b < self.num_qubits:
                raise ValueError(f"bad connection ({a}, {b}): need 0 <= a < b < {self.num_qubits}")
            if not 0 <= error < 1:
                raise ValueError(f"error rate of ({a}, {b}) must be in [0, 1), got {error}")
        if any(d is None for d in self.distances_from(0)):
            raise ValueError("chip is not connected, so some qubits could never meet")

    @property
    def edges(self):
        return sorted(self.errors)

    def error(self, a, b):
        return self.errors[min(a, b), max(a, b)]

    def connected(self, a, b):
        return (min(a, b), max(a, b)) in self.errors

    def neighbours(self, q):
        return sorted(b if a == q else a for a, b in self.errors if q in (a, b))

    def distances_from(self, start):
        """Number of hops from `start` to every qubit (breadth-first search)."""
        distance = [None] * self.num_qubits
        distance[start] = 0
        queue = deque([start])
        while queue:
            q = queue.popleft()
            for n in self.neighbours(q):
                if distance[n] is None:
                    distance[n] = distance[q] + 1
                    queue.append(n)
        return distance

    def shortest_path(self, start, end):
        """Fewest-hop path. Ties go to the lowest-numbered neighbour, so it is repeatable."""
        distance = self.distances_from(end)
        path = [start]
        while path[-1] != end:
            here = path[-1]
            path.append(next(n for n in self.neighbours(here) if distance[n] == distance[here] - 1))
        return path

    def symmetries(self):
        """Every relabelling of the qubits that keeps the connections the same.

        Ignores error rates. A line has 2 (itself and its mirror image), a ring of n has 2n.
        Built by extending a partial relabelling one qubit at a time, so it stays fast at 9 qubits.
        """
        partial = [()]
        for q in range(self.num_qubits):
            partial = [
                p + (image,)
                for p in partial
                for image in range(self.num_qubits)
                if image not in p
                and all(self.connected(q, r) == self.connected(image, p[r]) for r in range(q))
            ]
        return partial


def layout_edges(layout, n):
    if not 5 <= n <= 9:
        raise ValueError("chips have 5 to 9 qubits")
    line = [(i, i + 1) for i in range(n - 1)]
    if layout == "line":
        return line
    if layout == "ring":
        return line + [(0, n - 1)]
    if layout == "grid":
        if n not in GRID_SHAPES:
            raise ValueError(f"a grid needs {sorted(GRID_SHAPES)} qubits, not {n}")
        rows, cols = GRID_SHAPES[n]
        across = [(r * cols + c, r * cols + c + 1) for r in range(rows) for c in range(cols - 1)]
        down = [(r * cols + c, (r + 1) * cols + c) for r in range(rows - 1) for c in range(cols)]
        return across + down
    raise ValueError(f"unknown layout {layout!r}: use line, ring or grid")


def make_chip(layout, n, seed):
    """Chip with error rates drawn evenly from 0.5% to 5%. Same seed, same chip."""
    edges = sorted(layout_edges(layout, n))
    rates = np.random.default_rng(seed).uniform(MIN_ERROR, MAX_ERROR, len(edges))
    return Chip(f"{layout}{n}-s{seed}", n, {e: float(r) for e, r in zip(edges, rates)})


def load_chip(path):
    """Read {"name", "num_qubits", "connections": [{"qubits": [a, b], "error": e}, ...]}."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    errors = {}
    for connection in raw["connections"]:
        edge = tuple(sorted(connection["qubits"]))
        if edge in errors:
            raise ValueError(f"connection {edge} is listed twice")
        errors[edge] = float(connection["error"])
    return Chip(raw.get("name", Path(path).stem), raw["num_qubits"], errors)


def save_chip(chip, path):
    raw = {
        "name": chip.name,
        "num_qubits": chip.num_qubits,
        "connections": [{"qubits": list(e), "error": chip.errors[e]} for e in chip.edges],
    }
    Path(path).write_text(json.dumps(raw, indent=2), encoding="utf-8")
