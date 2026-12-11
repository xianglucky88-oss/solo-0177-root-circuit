from .decoder import decode
from .partition import Distribution, analyze, HIGH_PRECISION, _decimal_context
from .masks import ArcMask
from .entropy import entropy


def compare_masks(graph, left=ArcMask(), right=ArcMask()):
    a, b = decode(graph, left), decode(graph, right)
    # High-precision log normalizers make the difference exact to far beyond
    # float64 resolution: masking one very weak candidate must still produce a
    # nonzero, correctly signed log-mass change even when both log normalizers
    # are dominated by large baseline scores.
    log_left, marginals_left = analyze(graph, left, HIGH_PRECISION)
    log_right, marginals_right = analyze(graph, right, HIGH_PRECISION)
    p = Distribution(float(log_left), marginals_left)
    q = Distribution(float(log_right), marginals_right)
    with _decimal_context(HIGH_PRECISION):
        log_mass_delta = float(log_right - log_left)
    return {'lost': tuple(sorted(set(a.signature) - set(b.signature))),
            'gained': tuple(sorted(set(b.signature) - set(a.signature))),
            'score_delta': b.score - a.score,
            'log_mass_delta': log_mass_delta,
            'entropy_delta': entropy(graph, q) - entropy(graph, p)}
