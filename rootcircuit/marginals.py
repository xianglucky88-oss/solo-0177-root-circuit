from math import isfinite


def arc_marginals(graph, weights, order, inverse):
    """Arc inclusion probabilities from the matrix-tree cofactors.

    Tiny but nonzero probabilities are kept whenever the working precision can still
    separate them from zero; only values that have genuinely underflowed become
    exactly zero. A relaxed plausibility window tolerates round-off on near-certain
    and near-impossible arcs instead of rejecting a valid distribution.
    """
    result = dict.fromkeys((a.key for a in graph.arcs), 0.0)
    for (source, target), weight in weights.items():
        i = order[target]
        gradient = inverse[i][i]
        if source in order:
            gradient -= inverse[order[source]][i]
        probability = float(weight * gradient)
        if not isfinite(probability) or not -1e-9 <= probability <= 1 + 1e-9:
            raise ArithmeticError('invalid arc probability')
        if probability < 0.0:
            probability = 0.0
        elif probability > 1.0:
            probability = 1.0
        result[source, target] = probability
    return result
