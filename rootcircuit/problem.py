def require_feasible(result):
    if result.disconnected:
        raise ValueError(f'nodes unreachable from root: {result.disconnected}')
    return result.arcs
