def expand(tree, cycle, chosen, supernode):
    entry = next(arc.previous.target for arc in tree if arc.target == supernode)
    return tuple(arc.previous for arc in tree) + tuple(chosen[v] for v in cycle if v != entry)
