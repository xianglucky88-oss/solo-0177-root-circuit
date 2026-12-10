from dataclasses import dataclass


@dataclass(frozen=True)
class ArcMask:
    required: frozenset[tuple[int, int]] = frozenset()
    forbidden: frozenset[tuple[int, int]] = frozenset()

    def __post_init__(self):
        object.__setattr__(self, 'required', frozenset(self.required))
        object.__setattr__(self, 'forbidden', frozenset(self.forbidden))


def restrict(graph, mask=ArcMask()):
    known = {a.key for a in graph.arcs}
    if (mask.required & mask.forbidden or not (mask.required | mask.forbidden) <= known
            or len({target for _, target in mask.required}) != len(mask.required)):
        raise ValueError('incompatible arc mask')
    forced = {target: source for source, target in mask.required}
    return tuple(a for a in graph.arcs if a.key not in mask.forbidden
                 and forced.get(a.target, a.source) == a.source)
