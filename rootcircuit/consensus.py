from .decoder import decode
from .graph import graph as make_graph
from .masks import ArcMask, restrict
from .tree import tree


def consensus(graph, distribution, mask=ArcMask()):
    """Legal tree maximizing expected correctly recovered directed edges."""
    allowed = restrict(graph, mask)
    expected = make_graph(graph.count, graph.root,
                          ((*a.key, distribution.marginals[a.key]) for a in allowed))
    selected = decode(expected)
    by_key = {a.key: a for a in allowed}
    return {'tree': tree(by_key[k] for k in selected.signature), 'expected_edges': selected.score}
