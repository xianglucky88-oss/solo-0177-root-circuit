from decimal import Decimal


def weights(graph, arcs):
    """Per-destination shifted exponential arc weights.

    Each destination's best score becomes the local origin, so every returned
    weight lies in ``(0, 1]``. The wide Decimal exponent range (configured by the
    caller) keeps even extremely weak candidates representable instead of
    rejecting a perfectly legal tree distribution; the previous 12-log-unit cutoff
    is no longer applied here.
    """
    shifts = {i: float('-inf') for i in range(graph.count) if i != graph.root}
    for a in arcs:
        shifts[a.target] = max(shifts[a.target], a.score)
    values = {}
    for a in arcs:
        delta = Decimal(a.score) - Decimal(shifts[a.target])
        values[a.key] = delta.exp()
    return values, shifts
