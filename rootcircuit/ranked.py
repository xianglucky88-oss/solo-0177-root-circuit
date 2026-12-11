"""Budgeted k-best directed trees with certified prefix and optional mass."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from heapq import heappop, heappush
from itertools import count as serial_numbers

from .elimination import EXPONENT_WINDOW
from .masks import ArcMask
from .numeric import log1p_exact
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
    # Whether the omitted mass is exactly zero because every legal tree has been
    # listed. Distinguishes "all trees enumerated" from "trees remain but their
    # remaining mass is below the float reporting floor".
    mass_exhausted: bool | None


def _prefix_mass(log_normalizer, scores):
    """Captured and omitted probability mass of the listed prefix.

    Both masses are derived in the log domain from the matrix-tree normalizer. The
    omitted tail is obtained through an exact small-argument ``log1p`` expansion, so a
    tail far below the captured mass survives instead of collapsing to zero from a
    ``1 - 1`` style subtraction on already-normalized probabilities.
    """
    with localcontext() as context:
        context.prec = 512
        context.Emax = EXPONENT_WINDOW
        context.Emin = -EXPONENT_WINDOW
        log_terms = [
            (Decimal(score.numerator) / Decimal(score.denominator)) - log_normalizer
            for score in scores
        ]
        dominant = max(log_terms)
        # captured = sum(exp(term)) = exp(dominant) * sum(exp(term - dominant))
        captured_scale = sum(((term - dominant).exp() for term in log_terms), Decimal(0))
        log_captured = dominant + captured_scale.ln()
        if log_captured >= 0:
            # Numerical guard: a captured probability cannot exceed one.
            return 1.0, 0.0
        captured = log_captured.exp()
        # omitted = 1 - captured, evaluated without losing the tiny residual.
        log_omitted = log1p_exact(-captured)
        omitted = log_omitted.exp()
        return float(captured), float(omitted)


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
        return RankedTrees((), 1, None, 'infeasible', None, None, None)
    log_normalizer = log_normalizer_decimal(graph, mask) if measure_mass else None
    if graph.count == 1:
        return RankedTrees((initial[0],), 1, None, 'complete',
                           1.0 if measure_mass else None,
                           0.0 if measure_mass else None,
                           True if measure_mass else None)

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
    if log_normalizer is None:
        captured = omitted = exhausted = None
    elif not frontier:
        # Every legal tree has been enumerated: the prefix is the whole support.
        captured, omitted, exhausted = 1.0, 0.0, True
    else:
        captured, omitted = _prefix_mass(log_normalizer, scores)
        # Regions (and therefore legal trees) remain. A zero reported tail means the
        # residual mass fell below float precision, not that the support is exhausted.
        exhausted = False
    return RankedTrees(tuple(prefix), calls, score_bound, status,
                       captured, omitted, exhausted)
