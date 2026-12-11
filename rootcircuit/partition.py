from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal, localcontext
from itertools import product
from math import prod

from .arcweights import weights
from .elimination import log_det_inverse
from .feasible import feasibility
from .laplacian import laplacian
from .marginals import arc_marginals
from .masks import ArcMask, restrict
from .problem import require_feasible
from .reachability import reachable


@dataclass(frozen=True)
class Distribution:
    log_normalizer: float
    marginals: dict


#: Precision used for the public float distribution (far beyond float64 needs).
BASE_PRECISION = 256
#: Precision for log-partition differences and prefix-mass residuals that must
#: survive cancellation against log normalizers of magnitude up to 32 * 1e6.
HIGH_PRECISION = 512
#: Precision retry when extreme score spans make elimination lose a pivot.
RETRY_PRECISION = 4096
#: Exhaustive fallback is only used when the parent-choice product is small
#: enough to enumerate (same budget scale as ``enumerate_trees``).
ENUM_FALLBACK_LIMIT = 20_000

#: Score inputs are bounded by +/-1e6 and there are at most 32 nodes, so the
#: smallest exponential weight is around exp(-2e6) and determinant log-pivots
#: stay above roughly -64e6.  Widen the Decimal exponent range so no intermediate
#: value is lost to the default +/-999999 context limits.
_DECIMAL_EMAX = 10**9
_DECIMAL_EMIN = -(10**9)


@contextmanager
def _decimal_context(precision):
    with localcontext() as context:
        context.prec = precision
        context.Emax = _DECIMAL_EMAX
        context.Emin = _DECIMAL_EMIN
        yield context


def _matrix_analyze(graph, arcs, precision):
    """Matrix-tree pipeline; returns ``(log_z Decimal, marginals float dict)``."""
    with _decimal_context(precision):
        values, shifts = weights(graph, arcs)
        matrix, order = laplacian(graph, values)
        log_det, inverse = log_det_inverse(matrix)
        shift_total = sum((Decimal(v) for v in shifts.values()), Decimal(0))
        log_z = log_det + shift_total
        marginals = arc_marginals(graph, values, order, inverse)
        return Decimal(log_z), marginals


def _choice_groups(graph, mask):
    arcs = restrict(graph, mask)
    groups = {v: [] for v in range(graph.count) if v != graph.root}
    for a in arcs:
        groups[a.target].append(a)
    return arcs, groups


def _enumerate_analyze(graph, mask, precision):
    """Exhaustive tree weights ``exp(sum of actual arc scores)``.

    Used as a numerically exact-in-spirit fallback when the matrix elimination
    meets a span so extreme that fixed-precision cancellation hides the only
    root-connecting candidates.  Outputs are still rounded to double via
    ``float``, so quantities below the subnormal boundary become ``0.0``.
    """
    with _decimal_context(precision):
        _, groups = _choice_groups(graph, mask)
        targets = sorted(groups)
        # First pass: collect every legal tree score and the shared center.
        scored = []
        for choice in product(*(groups[v] for v in targets)):
            if len(reachable(graph.root, choice)) != graph.count:
                continue
            score = sum((Decimal(a.score) for a in choice), Decimal(0))
            scored.append((score, choice))
        if not scored:
            raise ValueError('no allowed spanning tree')
        center = max(score for score, _ in scored)
        terms = []
        zrel = Decimal(0)
        for score, choice in scored:
            weight = (score - center).exp()
            terms.append((weight, choice))
            zrel += weight
        log_z = center + zrel.ln()
        accum = {a.key: Decimal(0) for a in graph.arcs}
        for weight, choice in terms:
            probability = weight / zrel
            for a in choice:
                accum[a.key] += probability
        marginals = {key: float(value) for key, value in accum.items()}
        return Decimal(log_z), marginals


def _enumeration_size(graph, mask):
    _, groups = _choice_groups(graph, mask)
    if not groups:
        return 0
    return prod(len(options) for options in groups.values())


def analyze(graph, mask=ArcMask(), precision=BASE_PRECISION):
    """Run the probability/mass query at ``precision`` Decimal digits.

    Returns ``(log_normalizer_decimal, arc_marginals_float)``.  The log
    normalizer is ``log sum over legal trees of exp(tree score)`` using the
    actual arc-score sums.  Small parent-choice products are evaluated by
    exhaustive tree weighting (stable for arbitrarily large within-node score
    gaps); larger problems use the matrix-tree pipeline, with a higher
    precision retry if extreme spans defeat fixed-precision elimination.
    A feasible graph is never rejected merely because a candidate is weak.
    """
    if graph.count > 32:
        raise ValueError('partition supports up to 32 nodes')
    arcs = require_feasible(feasibility(graph, mask))
    if _enumeration_size(graph, mask) <= ENUM_FALLBACK_LIMIT:
        return _enumerate_analyze(graph, mask, precision)
    try:
        return _matrix_analyze(graph, arcs, precision)
    except ArithmeticError:
        # Singular pivot or out-of-range marginal from catastrophic
        # cancellation across an extreme score span.
        if precision < RETRY_PRECISION:
            return _matrix_analyze(graph, arcs, RETRY_PRECISION)
        raise


def log_normalizer_decimal(graph, mask=ArcMask()):
    """High-precision log partition function as a :class:`~decimal.Decimal`."""
    log_z, _ = analyze(graph, mask, HIGH_PRECISION)
    return log_z


def partition(graph, mask=ArcMask()):
    log_z, marginals = analyze(graph, mask, BASE_PRECISION)
    return Distribution(float(log_z), marginals)
