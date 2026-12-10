from itertools import product
from math import prod
from .masks import ArcMask, restrict
from .validation import valid_tree
from .tree import tree


def enumerate_trees(graph, mask=ArcMask(), *, limit=20_000):
    groups = {v: [] for v in range(graph.count) if v != graph.root}
    for a in restrict(graph, mask):
        groups[a.target].append(a)
    if prod(map(len, groups.values())) > limit:
        raise ValueError('enumeration budget exceeded')
    for arcs in product(*groups.values()):
        if valid_tree(graph, arcs, mask):
            yield tree(arcs)
