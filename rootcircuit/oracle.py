from math import exp, log, fsum
from .enumeration import enumerate_trees
from .masks import ArcMask
from .partition import Distribution


def enumerate_distribution(graph, mask=ArcMask()):
    trees = tuple(enumerate_trees(graph, mask))
    if not trees:
        raise ValueError('no allowed spanning tree')
    center = max(t.score for t in trees)
    weights = [exp(t.score - center) for t in trees]
    volume = fsum(weights)
    probabilities = {a.key: [] for a in graph.arcs}
    for t, w in zip(trees, weights):
        for a in t.arcs:
            probabilities[a.key].append(w / volume)
    return Distribution(center + log(volume), {k: fsum(p) for k, p in probabilities.items()})
