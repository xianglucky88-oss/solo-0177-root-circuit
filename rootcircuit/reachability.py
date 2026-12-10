def reachable(root, arcs):
    children = {}
    for a in arcs:
        children.setdefault(a.source, []).append(a.target)
    seen, queue = {root}, [root]
    for parent in queue:
        for child in children.get(parent, ()):
            if child not in seen:
                seen.add(child)
                queue.append(child)
    return frozenset(seen)
