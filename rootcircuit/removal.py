from .decoder import decode
from .masks import ArcMask
from .feasible import feasibility


def removal_losses(graph, mask=ArcMask()):
    best = decode(graph, mask)
    losses = {}
    for key in best.signature:
        masked = ArcMask(mask.required, mask.forbidden | {key})
        losses[key] = (None if key in mask.required or feasibility(graph, masked).disconnected
                       else best.score - decode(graph, masked).score)
    return losses
