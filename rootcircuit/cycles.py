def first_cycle(incoming):
    done = set()
    for v in sorted(incoming):
        path = {}
        while v in incoming and v not in done:
            if v in path:
                return tuple(node for node, at in path.items() if at >= path[v])
            path[v] = len(path)
            v = incoming[v].source
        done.update(path)
    return ()
