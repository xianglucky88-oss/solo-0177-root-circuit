"""Paired fixed-root predictions across two scoring versions — acceptance checks.

These examples are the visible reference for the semantics the library
promises: the tree probabilities follow the *exact* received arc records,
the coupling is the maximal one, and claimed numbers are stable.
"""
import sys
from decimal import Decimal
from fractions import Fraction
from math import exp, fsum

from rootcircuit import graph
from rootcircuit.enumeration import enumerate_trees
from rootcircuit.paired import PairedPrediction, paired_prediction, sample_pairs
from rootcircuit.versions import VersionRecords, score_version

ARCS = ((0, 1, 2), (0, 2, 1), (0, 3, 1), (1, 2, 5), (2, 1, 4),
        (2, 3, 4), (3, 2, 3), (1, 3, 1), (3, 1, 0))
UPDATED = tuple((s, t, c + (0.75 if (s, t) == (2, 1) else 0.0))
                for s, t, c in ARCS)


def _reference_probabilities(count, root, records):
    """Enumerate legal trees and score them with exact received records."""
    scores = {(s, t): Fraction(c) for s, t, c in records}
    trees = {}
    for candidate in enumerate_trees(graph(count, root,
                                           ((s, t, float(c)) for s, t, c in records))):
        trees[candidate.signature] = sum((scores[k] for k in candidate.signature),
                                         Fraction())
    center = max(trees.values())
    weights = {k: exp(float(v - center)) for k, v in trees.items()}
    volume = fsum(weights.values())
    return {k: v / volume for k, v in weights.items()}


def demo_paired_reference():
    """One-version tree probabilities and the theoretical switch rate."""
    predictor = paired_prediction((4, 0), ARCS, UPDATED, seed=17)
    assert predictor.comparable
    expected = _reference_probabilities(4, 0, ARCS)
    got = predictor.left_probabilities
    assert set(got) == set(expected)
    assert max(abs(got[k] - expected[k]) for k in expected) <= 1e-10
    shared = fsum(min(expected.get(k, 0.0),
                      _reference_probabilities(4, 0, UPDATED).get(k, 0.0))
                  for k in set(expected))
    assert abs(predictor.same_tree_probability - shared) <= 1e-10
    assert abs(predictor.theoretical_switch_rate - (1 - shared)) <= 1e-10
    return {'log_normalizer': predictor.left.log_normalizer(),
            'same_tree': predictor.same_tree_probability}


def demo_paired_samples():
    """Claimed pairs, deduplicated denominator and separated rates."""
    predictor = PairedPrediction(score_version(4, 0, ARCS),
                                 score_version(4, 0, UPDATED), seed=23)
    first = sample_pairs(predictor, [5, 1, 2, 3])
    again = sample_pairs(predictor, [3, 2, 1, 5, 3, 2, 1])
    assert {p.number: p.signatures for p in first.pairs} == {
        p.number: p.signatures for p in predictor.pairs}
    assert {p.number: p.signatures for p in again.pairs} == {
        p.number: p.signatures for p in first.pairs}
    assert len(predictor.pairs) == 4
    assert again.report['claimed'] == 4
    assert again.report['theoretical_switch_rate'] == first.report['theoretical_switch_rate']
    assert 0 <= again.report['observed_switch_rate'] <= 1
    assert again.report['switched'] == sum(p.switched for p in predictor.pairs)
    return {'claimed': again.report['claimed'],
            'theoretical': again.report['theoretical_switch_rate'],
            'observed': again.report['observed_switch_rate']}


def demo_paired_pending():
    """Unfinished versions stay pending; a tree-less version is incomparable."""
    left = VersionRecords(4, 0, expected_shards=('head', 'tail'))
    left.add('head', [r for r in ARCS if r[0] == 0])
    right = score_version(4, 0, UPDATED)
    predictor = PairedPrediction(left, right, seed=2)
    assert predictor.status == 'pending'
    assert predictor.probability('left', ARCS[:3]) is None
    assert predictor.probability('right', UPDATED[:3]) is not None
    last = PairedPrediction(score_version(3, 0, ((0, 1, 1), (1, 2, 1))),
                            score_version(3, 0, ((0, 1, 1),)))
    assert last.status == 'incomparable'
    return {'pending': predictor.status, 'incomparable': last.status}


def demo_paired_exact_scores():
    """Float tree scores can tie while the raw records still differ."""
    records = [(0, 1, '0.1'), (1, 2, '0.2'), (0, 2, '0.30000000000000004'),
               (2, 1, '0.0')]
    version = VersionRecords(3, 0)
    version.add('packet', records)
    version.seal()
    probabilities = version.probabilities()
    first = version.exact_tree_score(((0, 1), (1, 2)))
    second = version.exact_tree_score(((2, 1), (0, 2)))
    assert first != second
    assert probabilities[((0, 1), (1, 2))] != probabilities[((2, 1), (0, 2))]
    return {'distinct_exact_scores': [str(first), str(second)]}


DEMOS = {
    'paired_reference': demo_paired_reference,
    'paired_samples': demo_paired_samples,
    'paired_pending': demo_paired_pending,
    'paired_exact_scores': demo_paired_exact_scores,
}


def main():
    from argparse import ArgumentParser

    parser = ArgumentParser(description='Run paired-version acceptance examples.')
    parser.add_argument('demo', choices=(*DEMOS, 'all'))
    selected = parser.parse_args().demo
    names = DEMOS.keys() if selected == 'all' else (selected,)
    for name in names:
        DEMOS[name]()
        print(f'{name}: OK')


if __name__ == '__main__':
    main()
