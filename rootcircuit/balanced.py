def marginal_balance(graph, distribution):
    from math import fsum
    return tuple(fsum(distribution.marginals[a.key] for a in graph.arcs if a.target == i)
                 for i in range(graph.count))
