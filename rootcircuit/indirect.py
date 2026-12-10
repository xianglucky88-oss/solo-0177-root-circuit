from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class WorkingArc:
    source: int
    target: int
    weight: Fraction
    original: tuple[int, int]
    previous: 'WorkingArc | None' = None


def working(arcs):
    return tuple(WorkingArc(a.source, a.target, Fraction(a.score), a.key) for a in arcs)
