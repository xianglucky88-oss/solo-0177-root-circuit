from .indirect import WorkingArc


def contract(arcs, chosen, cycle, supernode):
    group = set(cycle)
    result = []
    for arc in arcs:
        source = supernode if arc.source in group else arc.source
        target = supernode if arc.target in group else arc.target
        if source == target:
            continue
        weight = arc.weight - chosen[arc.target].weight if target == supernode else arc.weight
        result.append(WorkingArc(source, target, weight, arc.original, arc))
    return tuple(result)
