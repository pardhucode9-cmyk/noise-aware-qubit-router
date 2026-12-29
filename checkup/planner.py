"""Which connections can be tested at the same time, and which to test next. Both use CP-SAT.

Two connections may not be tested together if they share a qubit, or if a third connection
joins them, because neighbouring gates disturb each other (crosstalk).
"""

from functools import cache

from ortools.sat.python import cp_model


@cache
def cliques(links):
    """Groups of connections where at most one can be tested at a time.

    For each connection (a, b): everything touching a or b.
    """
    at = {}
    for i, (a, b) in enumerate(links):
        at.setdefault(a, set()).add(i)
        at.setdefault(b, set()).add(i)
    groups = {frozenset(s) for s in at.values()}
    for i, (a, b) in enumerate(links):
        # Everything touching a conflicts with everything touching b: link i joins them.
        groups.add(frozenset(at[a] | at[b]))
    return tuple(sorted(tuple(sorted(g)) for g in groups if len(g) > 1))


@cache
def full_screen(links, time_limit=20):
    """Split all connections into as few parallel batches as possible (graph colouring)."""
    largest = max(cliques(links), key=len)
    for count in range(len(largest), len(links) + 1):
        model = cp_model.CpModel()
        x = [[model.new_bool_var("") for _ in range(count)] for _ in links]
        for row in x:
            model.add_exactly_one(row)
        for c in range(count):
            for g in cliques(links):
                model.add_at_most_one(x[i][c] for i in g)
        for c, i in enumerate(largest):  # these must all differ, so fix them
            model.add(x[i][c] == 1)
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = time_limit
        solver.parameters.num_workers = 1  # one thread, so the same batches come out every time
        if solver.solve(model) in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return tuple(tuple(i for i in range(len(links)) if solver.value(x[i][c])) for c in range(count))


def best_batch(links, value):
    """The set of connections that can be tested together with the highest total value."""
    model = cp_model.CpModel()
    x = [model.new_bool_var("") for _ in links]
    for g in cliques(links):
        model.add_at_most_one(x[i] for i in g)
    model.maximize(sum(int(1000 * v) * var for v, var in zip(value, x)))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2
    solver.parameters.num_workers = 1
    solver.solve(model)
    return [i for i, var in enumerate(x) if solver.value(var)]
