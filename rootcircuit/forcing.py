from .decoder import decode
from .feasible import feasibility
from .masks import ArcMask


def arc_regret(graph, key, mask=ArcMask()):
    best = decode(graph, mask)
    constrained = ArcMask(mask.required | {key}, mask.forbidden)
    if key in mask.forbidden or any(b == key[1] and (a, b) != key for a, b in mask.required):
        return None
    if feasibility(graph, constrained).disconnected:
        return None
    alternative = decode(graph, constrained)
    return {'loss': best.score - alternative.score, 'tree': alternative}
