def best_incoming(root, arcs):
    selected = {}
    for arc in arcs:
        if arc.target == root:
            continue
        prior = selected.get(arc.target)
        if prior is None or (-arc.weight, arc.original) < (-prior.weight, prior.original):
            selected[arc.target] = arc
    return selected
