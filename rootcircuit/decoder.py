from .feasible import feasibility
from .masks import ArcMask
from .problem import require_feasible
from .tree_regions import solve_tree


def decode(graph, mask=ArcMask()):
    arcs = require_feasible(feasibility(graph, mask))
    result, _ = solve_tree(graph, arcs)
    return result
