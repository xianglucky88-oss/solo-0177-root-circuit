from .edmonds import edmonds
from .feasible import feasibility
from .indirect import working
from .masks import ArcMask
from .problem import require_feasible
from .tree import tree


def decode(graph, mask=ArcMask()):
    arcs = require_feasible(feasibility(graph, mask))
    index = {a.key: a for a in arcs}
    selected, contractions = edmonds(working(arcs), graph.root, graph.count)
    return tree((index[a.original] for a in selected), contractions)
