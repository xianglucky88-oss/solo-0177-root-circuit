from .masks import ArcMask, restrict
from .reachability import reachable


def valid_tree(graph, arcs, mask=ArcMask()):
    arcs = tuple(arcs)
    keys = {a.key for a in arcs}
    return (len(arcs) == graph.count - 1 and len(keys) == len(arcs)
            and len({a.target for a in arcs}) == len(arcs)
            and set(arcs) <= set(restrict(graph, mask)) and mask.required <= keys
            and len(reachable(graph.root, arcs)) == graph.count)
