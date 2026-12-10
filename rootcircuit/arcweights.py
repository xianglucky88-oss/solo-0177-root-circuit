from decimal import Decimal


def weights(graph, arcs):
    shifts = {i: float('-inf') for i in range(graph.count) if i != graph.root}
    for a in arcs:
        shifts[a.target] = max(shifts[a.target], a.score)
    values = {}
    for a in arcs:
        delta = Decimal(a.score) - Decimal(shifts[a.target])
        if delta < -12:
            raise ValueError('partition supports at most 12 log units per destination')
        values[a.key] = delta.exp()
    return values, shifts
