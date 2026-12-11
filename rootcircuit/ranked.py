"""Budgeted k-best directed trees with certified prefix and optional mass."""
from dataclasses import dataclass
from fractions import Fraction
from heapq import heappop, heappush
from itertools import count as serial_numbers

from .masks import ArcMask
from .partition import HIGH_PRECISION, _decimal_context, log_normalizer_decimal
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


def _fraction_decimal(value):
    from decimal import Decimal
    return Decimal(value.numerator) / Decimal(value.denominator)


def _mass(log_normalizer, scores):
    """Return ``(captured_mass, omitted_mass)`` as double-precision floats.

    The log normalizer covers every legal tree, while ``scores`` are the exact
    rational scores of the emitted prefix in descending order (the first one is
    the global MAP tree).  All relative weights are formed around the prefix
    maximum before subtraction, so a residual as small as the double-precision
    subnormal boundary survives instead of being cancelled inside ``1 - captured``
    at ordinary precision.  Quantities below the float rounding boundary convert
    to ``0.0`` by ordinary nearest-even rounding.
    """
    from decimal import Decimal

    with _decimal_context(HIGH_PRECISION):
        top = _fraction_decimal(scores[0])
        prefix_terms = [(_fraction_decimal(score) - top).exp() for score in scores]
        prefix_volume = sum(prefix_terms, Decimal(0))
        total_log_relative = log_normalizer - top
        # C = prefix_volume / exp(total_log_relative), evaluated in log space.
        captured = (prefix_volume.ln() - total_log_relative).exp()
        if captured > 1:
            captured = Decimal(1)
        elif captured < 0:
            captured = Decimal(0)
        omitted = Decimal(1) - captured
        if omitted < 0:
            omitted = Decimal(0)
        return float(captured), float(omitted)


def ranked_trees(graph, mask=ArcMask(), *, count=5, max_solves=1_000, measure_mass=False):
    """Return certified trees in descending score and deterministic tie order.

    Unsolved regions inherit their parent's best score as an upper bound.
    ``max_solves`` counts constrained MAP solves, including infeasible regions.
    Optional mass uses the existing matrix-tree normalizer and its input bounds
    (at most 32 nodes and the graph's arc-score absolute limit).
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
