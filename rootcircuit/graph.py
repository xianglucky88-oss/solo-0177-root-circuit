from dataclasses import dataclass
from math import isfinite
from .arc import Arc


@dataclass(frozen=True)
class ArcGraph:
    count: int
    root: int
    arcs: tuple[Arc, ...]


def graph(count, root, values):
    if (type(count) is not int or not 1 <= count <= 96
            or type(root) is not int or not 0 <= root < count):
        raise ValueError('invalid node count or root')
    result = {}
    for source, target, score in values:
        if (type(source) is not int or type(target) is not int or source == target
                or not 0 <= source < count or not 0 <= target < count or target == root
                or not isfinite(score) or abs(score) > 1e6 or (source, target) in result):
            raise ValueError('invalid or duplicate arc')
        result[source, target] = Arc(source, target, float(score))
    return ArcGraph(count, root, tuple(result[k] for k in sorted(result)))
