def arc_marginals(graph, weights, order, inverse):
    result = dict.fromkeys((a.key for a in graph.arcs), 0.0)
    for (source, target), weight in weights.items():
        i = order[target]
        gradient = inverse[i][i]
        if source in order:
            gradient -= inverse[order[source]][i]
        probability = float(weight * gradient)
        if not -1e-12 <= probability <= 1 + 1e-12:
            raise ArithmeticError('invalid arc probability')
        result[source, target] = min(1.0, max(0.0, probability))
    return result
