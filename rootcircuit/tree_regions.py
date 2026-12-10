"""Disjoint partitions of a constrained directed-tree problem."""
from fractions import Fraction

from .edmonds import edmonds
from .feasible import feasibility
from .indirect import working
from .masks import ArcMask
from .tree import tree


def solve_tree(graph, arcs):
    by_key = {arc.key: arc for arc in arcs}
    selected, contractions = edmonds(working(arcs), graph.root, graph.count)
    candidate = tree((by_key[arc.original] for arc in selected), contractions)
    return candidate, sum((arc.weight for arc in selected), Fraction())


def best_in_region(graph, region):
    result = feasibility(graph, region)
    return None if result.disconnected else solve_tree(graph, result.arcs)


def alternatives(region, winner):
    """Partition the alternatives by the first differing unforced parent."""
    prefix = set(region.required)
    for arc in winner.arcs:
        key = arc.key
        if key not in prefix:
            yield ArcMask(frozenset(prefix), region.forbidden | {key})
            prefix.add(key)
