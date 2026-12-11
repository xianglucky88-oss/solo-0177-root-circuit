"""Deterministic demonstrations through the public APIs."""
from contextlib import contextmanager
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
    with rejected():
        partition(graph(3, 0, ((0, 1, 40), (2, 1, 0), (0, 2, 0))))
    return {'log_z': direct.log_normalizer, 'trees': len(tuple(enumerate_trees(g)))}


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
    from math import exp, isclose
    from rootcircuit import graph, ranked_trees

    arcs = graph(3, 0, [(0, 1, 0), (0, 2, 0), (1, 2, 2), (2, 1, 1)])
    result = ranked_trees(arcs, count=2, measure_mass=True)
    assert [tree.score for tree in result.trees] == [2, 1]
    assert isclose(result.omitted_mass, 1 / (1 + exp(1) + exp(2)))
    stopped = ranked_trees(arcs, count=3, max_solves=1)
    assert stopped.status == 'budget_exhausted' and stopped.next_score_upper_bound == 2
    assert stopped.trees == result.trees[:1]
    full = ranked_trees(arcs, count=4)
    assert full.status == 'complete' and [tree.score for tree in full.trees] == [2, 1, 0]


def demo_paired():
    from decimal import Decimal
    from rootcircuit import paired_prediction, sample_pairs
    old = ARCS
    new = tuple((s, t, c + (0.75 if (s, t) == (2, 1) else 0.0))
                for s, t, c in ARCS)
    predictor = paired_prediction((4, 0), old, new, seed=17)
    assert predictor.status == 'comparable'
    assert 0 <= predictor.theoretical_switch_rate <= 1
    first = sample_pairs(predictor, [4, 1, 2])
    again = sample_pairs(predictor, [2, 1, 4, 4, 1])
    assert {p.number: p.signatures for p in first.pairs} == {
        p.number: p.signatures for p in again.pairs}
    assert again.report['claimed'] == 3
    assert again.report['theoretical_switch_rate'] == first.report[
        'theoretical_switch_rate']
    # Float tree scores can tie while the exact records still distinguish them.
    tied = [(0, 1, '0.1'), (1, 2, '0.2'), (0, 2, '0.30000000000000004'),
            (2, 1, '0.0')]
    from rootcircuit import VersionRecords
    version = VersionRecords(3, 0)
    version.add('packet', tied)
    version.seal()
    assert version.exact_tree_score(((0, 1), (1, 2))) != version.exact_tree_score(
        ((2, 1), (0, 2)))
    # An unfinished version keeps the pair pending; a tree-less one is incomparable.
    pending = VersionRecords(4, 0, expected_shards=('head', 'tail'))
    pending.add('head', [r for r in ARCS if r[0] == 0])
    waiting = paired_prediction((4, 0), pending, new)
    assert waiting.status == 'pending'
    from rootcircuit import score_version
    broken = paired_prediction((3, 0), [(0, 1, 1), (1, 2, 1)], [(0, 1, 1)])
    assert broken.status == 'incomparable'
    return {'theoretical': predictor.theoretical_switch_rate,
            'observed': again.report['observed_switch_rate']}


DEMOS = {
    'paired': demo_paired,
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
