from .decoder import decode
from .partition import partition
from .masks import ArcMask
from .entropy import entropy


def compare_masks(graph, left=ArcMask(), right=ArcMask()):
    a, b = decode(graph, left), decode(graph, right)
    p, q = partition(graph, left), partition(graph, right)
    return {'lost': tuple(sorted(set(a.signature) - set(b.signature))),
            'gained': tuple(sorted(set(b.signature) - set(a.signature))),
            'score_delta': b.score - a.score, 'log_mass_delta': q.log_normalizer - p.log_normalizer,
            'entropy_delta': entropy(graph, q) - entropy(graph, p)}
