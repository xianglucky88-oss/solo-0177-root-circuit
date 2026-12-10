from decimal import Decimal


def laplacian(graph, weights):
    order = {v: i for i, v in enumerate(v for v in range(graph.count) if v != graph.root)}
    matrix = [[Decimal(0) for _ in order] for _ in order]
    for (source, target), weight in weights.items():
        row = order[target]
        matrix[row][row] += weight
        if source in order:
            matrix[row][order[source]] -= weight
    return matrix, order
