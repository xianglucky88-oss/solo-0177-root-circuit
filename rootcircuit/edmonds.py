from .incoming import best_incoming
from .cycles import first_cycle
from .contraction import contract
from .expansion import expand


def edmonds(arcs, root, next_node):
    chosen = best_incoming(root, arcs)
    cycle = first_cycle(chosen)
    if not cycle:
        return tuple(chosen.values()), ()
    compressed = contract(arcs, chosen, cycle, next_node)
    result, contractions = edmonds(compressed, root, next_node + 1)
    return expand(result, cycle, chosen, next_node), (cycle, *contractions)
