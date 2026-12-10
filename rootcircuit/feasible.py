from dataclasses import dataclass
from .masks import restrict
from .reachability import reachable


@dataclass(frozen=True)
class Feasible:
    arcs: tuple
    disconnected: tuple[int, ...]


def feasibility(graph, mask):
    arcs = restrict(graph, mask)
    seen = reachable(graph.root, arcs)
    return Feasible(arcs, tuple(v for v in range(graph.count) if v not in seen))
