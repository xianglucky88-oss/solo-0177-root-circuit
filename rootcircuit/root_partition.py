from .graph import graph as create
from .partition import partition


def root_partitions(count, bidirectional_arcs):
    """Per-root tree partition for a common directed arc preference table."""
    values = tuple(bidirectional_arcs)
    graphs = tuple(create(count, r, (a for a in values if a[1] != r)) for r in range(count))
    return tuple(partition(g).log_normalizer for g in graphs)
