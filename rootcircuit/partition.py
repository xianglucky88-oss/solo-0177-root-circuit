from dataclasses import dataclass
from decimal import Decimal, localcontext
from .arcweights import weights
from .elimination import det_inverse
from .feasible import feasibility
from .laplacian import laplacian
from .marginals import arc_marginals
from .masks import ArcMask
from .problem import require_feasible


@dataclass(frozen=True)
class Distribution:
    log_normalizer: float
    marginals: dict


def _terms(graph, mask):
    if graph.count > 32:
        raise ValueError('partition supports up to 32 nodes')
    arcs = require_feasible(feasibility(graph, mask))
    values, shifts = weights(graph, arcs)
    matrix, order = laplacian(graph, values)
    determinant, inverse = det_inverse(matrix)
    log_z = determinant.ln() + sum(Decimal(v) for v in shifts.values())
    return log_z, values, order, inverse


def log_normalizer_decimal(graph, mask):
    with localcontext() as context:
        context.prec = 256
        log_z, _, _, _ = _terms(graph, mask)
        return log_z


def partition(graph, mask=ArcMask()):
    with localcontext() as context:
        context.prec = 256
        log_z, values, order, inverse = _terms(graph, mask)
        return Distribution(float(log_z), arc_marginals(graph, values, order, inverse))
