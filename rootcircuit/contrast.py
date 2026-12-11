from .decoder import decode
from .partition import partition, log_normalizer_decimal
from .masks import ArcMask
from .entropy import entropy


def compare_masks(graph, left=ArcMask(), right=ArcMask()):
    a, b = decode(graph, left), decode(graph, right)
    p, q = partition(graph, left), partition(graph, right)
    # Subtract the normalizers at full Decimal precision before rounding, so a small
    # but genuine mass change remains visible even when the two float log values are
    # indistinguishable. When the restricted side has no legal tree the partition
    # calls above raise exactly as before.
    log_left, log_right = log_normalizer_decimal(graph, left), log_normalizer_decimal(graph, right)
    return {'lost': tuple(sorted(set(a.signature) - set(b.signature))),
            'gained': tuple(sorted(set(b.signature) - set(a.signature))),
            'score_delta': b.score - a.score,
            'log_mass_delta': float(log_right - log_left),
            'entropy_delta': entropy(graph, q) - entropy(graph, p)}
