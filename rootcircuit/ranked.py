"""Budgeted k-best directed trees with certified prefix and optional mass."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from heapq import heappop, heappush
from itertools import count as serial_numbers

from .masks import ArcMask
from .partition import log_normalizer_decimal
from .tree import Tree
from .tree_regions import alternatives, best_in_region


@dataclass(frozen=True)
class RankedTrees:
    trees: tuple[Tree, ...]
    oracle_calls: int
    next_score_upper_bound: Fraction | None
    status: str
    captured_mass: float | None
    omitted_mass: float | None


def _mass(log_normalizer, scores):
    with localcontext() as context:
        context.prec = 256
        probabilities = ((Decimal(score.numerator) / Decimal(score.denominator) - log_normalizer).exp()
                         for score in scores)
        captured = min(Decimal(1), sum(probabilities, Decimal(0)))
        return float(captured), float(1 - captured)


def ranked_trees(graph, mask=ArcMask(), *, count=5, max_solves=1_000, measure_mass=False):
    """Return certified trees in descending score and deterministic tie order.

    Unsolved regions inherit their parent's best score as an upper bound.
    ``max_solves`` counts constrained MAP solves, including infeasible regions.
    Optional mass uses the existing matrix-tree normalizer and its input bounds.
    """
    if (type(count) is not int or not 1 <= count <= 256
            or type(max_solves) is not int or not 1 <= max_solves <= 10_000):
        raise ValueError('invalid ranked search budget')
    initial = best_in_region(graph, mask)
    if initial is None:
        return RankedTrees((), 1, None, 'infeasible', None, None)
    log_normalizer = log_normalizer_decimal(graph, mask) if measure_mass else None
    if graph.count == 1:
        return RankedTrees((initial[0],), 1, None, 'complete',
                           1.0 if measure_mass else None, 0.0 if measure_mass else None)

    serial = serial_numbers()
    # A solved regional optimum ties ahead of unsolved regions with the same
    # bound. The discovery order breaks any remaining equal-priority ties.
    winner, score = initial
    frontier = [(-score, False, next(serial), mask, winner)]
    prefix, scores = [], []
    calls = 1
    while frontier and len(prefix) < count:
        priority, pending, _, region, selected = frontier[0]
        if pending and calls == max_solves:
            break
        heappop(frontier)
        if pending:
            calls += 1
            solved = best_in_region(graph, region)
            if solved is not None:
                winner, score = solved
                heappush(frontier, (-score, False, next(serial), region, winner))
            continue
        prefix.append(selected)
        scores.append(-priority)
        for alternate in alternatives(region, selected):
            heappush(frontier, (priority, True, next(serial), alternate, None))

    status = 'complete' if not frontier else 'rank_limit' if len(prefix) == count else 'budget_exhausted'
    score_bound = -frontier[0][0] if frontier else None
    captured, omitted = (None, None) if log_normalizer is None else _mass(log_normalizer, scores)
    if measure_mass and not frontier:
        captured, omitted = 1.0, 0.0
    return RankedTrees(tuple(prefix), calls, score_bound, status, captured, omitted)
