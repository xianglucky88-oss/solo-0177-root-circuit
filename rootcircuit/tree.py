from dataclasses import dataclass
from math import fsum


@dataclass(frozen=True)
class Tree:
    arcs: tuple
    score: float
    contractions: tuple = ()

    @property
    def signature(self):
        return tuple(a.key for a in self.arcs)


def tree(arcs, contractions=()):
    arcs = tuple(sorted(arcs, key=lambda a: a.target))
    return Tree(arcs, fsum(a.score for a in arcs), contractions)
