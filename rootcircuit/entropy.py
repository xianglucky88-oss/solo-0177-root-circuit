from math import fsum


def entropy(graph, distribution):
    mean = fsum(a.score * distribution.marginals[a.key] for a in graph.arcs)
    value = distribution.log_normalizer - mean
    if value < -1e-7:
        raise ArithmeticError('distribution entropy must be nonnegative')
    return max(0.0, value)
