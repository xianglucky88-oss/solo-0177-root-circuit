"""Deterministic demonstrations through the public APIs."""
from contextlib import contextmanager
from math import isclose
from rootcircuit import *


ARCS = ((0, 1, 2), (0, 2, 1), (0, 3, 1), (1, 2, 5), (2, 1, 4),
        (2, 3, 4), (3, 2, 3), (1, 3, 1), (3, 1, 0))


def example():
    return graph(4, 0, ARCS)


@contextmanager
def rejected():
    """Verify that a demo's invalid input raises ValueError."""
    try:
        yield
    except ValueError:
        return
    raise AssertionError('expected ValueError')


def demo_decode():
    g = example()
    result = decode(g)
    assert result.score == 11 and result.contractions and valid_tree(g, result.arcs)
    with rejected():
        decode(graph(3, 0, ((1, 2, 4), (2, 1, 3))))
    return {'arcs': result.signature, 'cycle': result.contractions}


def demo_forced():
    g = example()
    report = arc_regret(g, (0, 2))
    assert (0, 2) in report['tree'].signature and report['loss'] == 2
    with rejected():
        decode(g, ArcMask(frozenset({(1, 2), (2, 1)})))
    return {'loss': report['loss'], 'arcs': report['tree'].signature}


def demo_matrix():
    g = example()
    direct, exact = partition(g), enumerate_distribution(g)
    assert abs(direct.log_normalizer - exact.log_normalizer) < 1e-11
    assert max(abs(exact.marginals[k] - v) for k, v in direct.marginals.items()) < 1e-11
    # A wide per-destination score gap is a legal input: the distribution is still
    # solved and the tiny competing marginal is retained rather than rejected or
    # flattened to zero.
    wide = graph(3, 0, ((0, 1, 40), (2, 1, 0), (0, 2, 0)))
    spread = partition(wide)
    reference = enumerate_distribution(wide)
    assert isclose(spread.log_normalizer, reference.log_normalizer, abs_tol=1e-10)
    assert spread.marginals[(2, 1)] > 0
    assert isclose(spread.marginals[(2, 1)], reference.marginals[(2, 1)], rel_tol=1e-12)
    return {'log_z': direct.log_normalizer, 'trees': len(tuple(enumerate_trees(g))),
            'weak_marginal': spread.marginals[(2, 1)]}


def demo_conditioned():
    g = example()
    p = partition(g, ArcMask(frozenset({(0, 1)})))
    balance = marginal_balance(g, p)
    assert p.marginals[(0, 1)] == 1 and p.marginals[(2, 1)] == 0
    assert all(abs(b - e) < 1e-12 for b, e in zip(balance, (0, 1, 1, 1)))
    with rejected():
        partition(g, ArcMask(frozenset({(0, 1)}), frozenset({(0, 1)})))
    return balance


def demo_contrast():
    g = example()
    report = compare_masks(g, right=ArcMask(forbidden=frozenset({(0, 1)})))
    assert report['lost'] and report['log_mass_delta'] < 0 and report['score_delta'] < 0
    # Forbidding only a very low-probability candidate leaves the MAP tree intact, but
    # the total legal-tree mass still drops. The high-precision delta must surface the
    # small change instead of reporting zero.
    gentle = graph(3, 0, ((0, 1, 0), (2, 1, -30), (0, 2, 0), (1, 2, 0)))
    before = decode(gentle)
    subtle = compare_masks(gentle, right=ArcMask(forbidden=frozenset({(2, 1)})))
    assert decode(gentle, ArcMask(forbidden=frozenset({(2, 1)}))).signature == before.signature
    assert subtle['log_mass_delta'] < 0
    with rejected():
        compare_masks(g, right=ArcMask(forbidden=frozenset(a[:2] for a in ARCS if a[0] == 0)))
    return report


def demo_consensus():
    g = example()
    model = partition(g)
    result = consensus(g, model)
    reference = max(sum(model.marginals[k] for k in v.signature) for v in enumerate_trees(g))
    assert valid_tree(g, result['tree'].arcs) and abs(reference - result['expected_edges']) < 1e-12
    with rejected():
        consensus(g, model, ArcMask(frozenset({(1, 2), (2, 1)})))
    return {'expected_edges': result['expected_edges'], 'arcs': result['tree'].signature}


def demo_sensitivity():
    g = graph(4, 0, ((0, 1, 4), (1, 2, 3), (2, 3, 3), (1, 3, 2)))
    changes = removal_losses(g)
    assert changes[(0, 1)] is None and changes[(2, 3)] == 1
    with rejected():
        removal_losses(g, ArcMask(forbidden=frozenset({(0, 2)})))
    return sorted(changes.items())


def demo_root():
    from math import log
    arcs = tuple((a, b, 0) for a in range(4) for b in range(4) if a != b)
    values = root_partitions(4, arcs)
    assert all(abs(v - log(16)) < 1e-12 for v in values)
    with rejected():
        root_partitions(2, ((0, 1, 1),))
    return values


def demo_accuracy():
    g = example()
    primary = decode(g)
    alternative = decode(g, ArcMask(forbidden=frozenset({(0, 1)})))
    n, d = edge_accuracy(primary, alternative)
    assert d == 3 and 0 <= n < d
    with rejected():
        edge_accuracy(primary, decode(graph(1, 0, ())))
    return n, d


def demo_entropy():
    g = graph(3, 0, ((0, 1, 3), (1, 2, -2)))
    p = partition(g)
    assert p.log_normalizer == 1 and entropy(g, p) < 1e-12
    with rejected():
        tuple(enumerate_trees(example(), limit=1))
    return {'entropy': entropy(g, p), 'score': decode(g).score}


def demo_ranked_trees():
    from math import exp
    from rootcircuit import graph, ranked_trees

    arcs = graph(3, 0, [(0, 1, 0), (0, 2, 0), (1, 2, 2), (2, 1, 1)])
    result = ranked_trees(arcs, count=2, measure_mass=True)
    assert [tree.score for tree in result.trees] == [2, 1]
    assert isclose(result.omitted_mass, 1 / (1 + exp(1) + exp(2)))
    assert result.mass_exhausted is False
    stopped = ranked_trees(arcs, count=3, max_solves=1)
    assert stopped.status == 'budget_exhausted' and stopped.next_score_upper_bound == 2
    assert stopped.trees == result.trees[:1]
    full = ranked_trees(arcs, count=4)
    assert full.status == 'complete' and [tree.score for tree in full.trees] == [2, 1, 0]
    # Listing every legal tree reports an exactly zero tail marked as exhausted,
    # distinct from a merely rounded-away residual.
    enumerated = ranked_trees(arcs, count=4, measure_mass=True)
    assert enumerated.status == 'complete'
    assert enumerated.mass_exhausted is True and enumerated.omitted_mass == 0.0
    # With a dominant tree and an extremely weak alternative, the prefix captures
    # essentially all float-visible mass while legal trees still remain: the tail can
    # display as zero without being claimed exhausted.
    skewed = graph(3, 0, [(0, 1, 0), (0, 2, 0), (1, 2, 0), (2, 1, -800)])
    probe = ranked_trees(skewed, count=1, measure_mass=True)
    assert probe.status != 'complete' and probe.mass_exhausted is False
    assert probe.omitted_mass >= 0.0
    return {'omitted_mass': result.omitted_mass,
            'exhausted': enumerated.mass_exhausted,
            'residual_tail': probe.omitted_mass}


DEMOS = {
    'ranked_trees': demo_ranked_trees,
    'decode': demo_decode,
    'forced': demo_forced,
    'matrix': demo_matrix,
    'conditioned': demo_conditioned,
    'contrast': demo_contrast,
    'consensus': demo_consensus,
    'sensitivity': demo_sensitivity,
    'root': demo_root,
    'accuracy': demo_accuracy,
    'entropy': demo_entropy,
}


def main():
    from argparse import ArgumentParser

    parser = ArgumentParser(description='Run one or all deterministic workflow examples.')
    parser.add_argument('workflow', choices=(*DEMOS, 'all'))
    selected = parser.parse_args().workflow
    names = DEMOS.keys() if selected == 'all' else (selected,)
    for name in names:
        DEMOS[name]()
        print(f'{name}: OK')


if __name__ == '__main__':
    main()
