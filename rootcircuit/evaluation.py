def edge_accuracy(predicted, reference):
    if {a.target for a in predicted.arcs} != {a.target for a in reference.arcs}:
        raise ValueError('tree target sets differ')
    expected = set(reference.signature)
    return sum(a.key in expected for a in predicted.arcs), len(reference.arcs)
