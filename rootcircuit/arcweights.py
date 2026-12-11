from decimal import Decimal


def weights(graph, arcs):
    """Exponential arc weights shifted per destination by its best score.

    Every legal tree picks exactly one incoming arc per non-root node, so the
    per-destination shift is a constant factor across all trees: the shifted
    matrix-tree partition differs from ``sum exp(tree score)`` by the single
    additive constant ``sum of shifts`` in log space.  No score-span cutoff is
    applied: candidates whose scores differ greatly still contribute, and the
    downstream high-precision log-space handling rounds their tiny probabilities
    to zero only when they fall below the floating-point rounding boundary.
    """
    shifts = {i: float('-inf') for i in range(graph.count) if i != graph.root}
    for a in arcs:
        shifts[a.target] = max(shifts[a.target], a.score)
    values = {}
    for a in arcs:
        delta = Decimal(a.score) - Decimal(shifts[a.target])
        values[a.key] = delta.exp()
    return values, shifts
