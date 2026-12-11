"""Self-checks for the paired scoring-version predictor (author-side test)."""
import unittest
from fractions import Fraction
from math import exp, fsum

from rootcircuit import graph
from rootcircuit.enumeration import enumerate_trees
from rootcircuit.paired import PairedPrediction, sample_pairs
from rootcircuit.versions import VersionRecords, score_version

ARCS = ((0, 1, 2), (0, 2, 1), (0, 3, 1), (1, 2, 5), (2, 1, 4),
        (2, 3, 4), (3, 2, 3), (1, 3, 1), (3, 1, 0))
OTHER = tuple((s, t, c + (0.75 if (s, t) == (2, 1) else 0.0)) for s, t, c in ARCS)


def reference(graph_, records):
    scores = {(s, t): Fraction(c) for s, t, c in records}
    trees = {}
    for candidate in enumerate_trees(graph_):
        trees[candidate.signature] = sum((scores[k] for k in candidate.signature),
                                         Fraction())
    center = max(trees.values())
    weights = {k: exp(float(v - center)) for k, v in trees.items()}
    volume = fsum(weights.values())
    return trees, {k: v / volume for k, v in weights.items()}


class PairedTests(unittest.TestCase):
    def test_probabilities_match_reference(self):
        g = graph(4, 0, ARCS)
        a = score_version(4, 0, ARCS)
        _, expected = reference(g, ARCS)
        got = a.probabilities()
        self.assertEqual(set(got), set(expected))
        for key in expected:
            self.assertLess(abs(got[key] - expected[key]), 1e-12)

    def test_optimal_mass_and_marginals(self):
        a = score_version(4, 0, ARCS)
        b = score_version(4, 0, OTHER)
        p = PairedPrediction(a, b, seed=11)
        left = p.left_probabilities
        right = p.right_probabilities
        shared = fsum(min(left.get(k, 0.0), right.get(k, 0.0))
                      for k in set(left) | set(right))
        self.assertLess(abs(p.same_tree_probability - shared), 1e-12)
        self.assertLess(abs(p.theoretical_switch_rate - (1 - shared)), 1e-12)
        counts_left, counts_right = {}, {}
        n = 3000
        for number in range(n):
            pair = p.pair(number)
            counts_left[pair.left.signature] = counts_left.get(pair.left.signature, 0) + 1
            counts_right[pair.right.signature] = counts_right.get(pair.right.signature, 0) + 1
        for key, value in left.items():
            self.assertLess(abs(counts_left.get(key, 0) / n - value), 0.03)
        for key, value in right.items():
            self.assertLess(abs(counts_right.get(key, 0) / n - value), 0.03)

    def test_exact_tie_breaking(self):
        # Both trees display a 0.30000000000000004 score in float, but the raw
        # decimal records give them distinguishable exact sums.
        base = [(0, 1, '0.1'), (1, 2, '0.2'), (0, 2, '0.30000000000000004'),
                (2, 1, '0.0')]
        a = VersionRecords(3, 0)
        a.add('s', base)
        a.seal()
        probs = a.probabilities()
        self.assertEqual(len(probs), 3)
        first = a.exact_tree_score(((0, 1), (1, 2)))
        second = a.exact_tree_score(((2, 1), (0, 2)))
        self.assertNotEqual(first, second)
        self.assertNotEqual(probs[((0, 1), (1, 2))], probs[((2, 1), (0, 2))])
        # Displayed float scores of those two trees are equal.
        displayed = {t.signature: t.score
                     for t in enumerate_trees(graph(3, 0, [((s), t, float(c)) for s, t, c in base]))}
        self.assertEqual(displayed[((0, 1), (1, 2))], displayed[((2, 1), (0, 2))])

    def test_arc_only_in_one_version(self):
        a = score_version(3, 0, ((0, 1, 2), (0, 2, 1), (1, 2, 3), (2, 1, 4)))
        b = score_version(3, 0, ((0, 1, 2), (0, 2, 1), (1, 2, 3)))
        p = PairedPrediction(a, b, seed=3)
        self.assertEqual(p.status, 'comparable')
        # (2,1) only appears in version a, so no shared mass there.
        self.assertTrue(any(pair.left.signature != pair.right.signature
                            for pair in (p.pair(n) for n in range(50))))
        self.assertEqual(b.tree(((2, 1), (0, 2))), None)

    def test_pending_then_sealed(self):
        g = graph(4, 0, ARCS)
        a = VersionRecords(4, 0, expected_shards=('x', 'y'))
        a.add('x', [r for r in ARCS if r[0] == 0])
        b = score_version(4, 0, OTHER)
        p = PairedPrediction(a, b, seed=1)
        self.assertEqual(p.status, 'pending')
        self.assertIsNone(p.probability('left', ARCS[:3]))
        self.assertIsNotNone(p.probability('right', OTHER[:3]))
        with self.assertRaises(ValueError):
            p.pair(0)
        a.add('y', [r for r in ARCS if r[0] != 0])
        self.assertTrue(a.ready)
        self.assertEqual(p.status, 'comparable')

    def test_shard_and_order_invariance(self):
        numbers = list(range(40))
        a1 = score_version(4, 0, ARCS)
        b1 = score_version(4, 0, OTHER)
        p1 = PairedPrediction(a1, b1, seed=99)
        got = [p1.pair(n).signatures for n in numbers]

        a2 = VersionRecords(4, 0, expected_shards={'s1', 's2', 's3'})
        a2.add('s3', [ARCS[7], ARCS[2]])
        a2.add('s1', ARCS[0:3])
        a2.add('s2', ARCS[3:7] + (ARCS[8],))
        b2 = VersionRecords(4, 0)
        for record in reversed(OTHER):
            b2.add(('pkt', record[0]), [record])
        b2.seal()
        p2 = PairedPrediction(a2, b2, seed=99)
        for n in reversed(numbers):
            pass
        got2 = [p2.pair(n).signatures for n in numbers]
        self.assertEqual(got, got2)

    def test_repeat_claims_do_not_change_denominator(self):
        a = score_version(4, 0, ARCS)
        b = score_version(4, 0, OTHER)
        p = PairedPrediction(a, b, seed=5)
        first = sample_pairs(p, [1, 2, 3])
        again = sample_pairs(p, [3, 2, 1, 3, 2, 1])
        self.assertEqual(len(again.pairs), 6)
        self.assertEqual(again.report['claimed'], 3)
        self.assertEqual(first.report['claimed'], 3)
        self.assertEqual([x.signatures for x in first.pairs],
                         [x.signatures for x in sample_pairs(p, [1, 2, 3]).pairs])

    def test_incomparable_only_that_graph(self):
        a = score_version(3, 0, ((0, 1, 1), (1, 2, 1)))
        b = score_version(3, 0, ((0, 1, 1),))
        p = PairedPrediction(a, b)
        self.assertEqual(p.status, 'incomparable')
        with self.assertRaises(ValueError):
            p.pair(0)
        # A comparable graph still works.
        c = score_version(3, 0, ((0, 1, 1), (0, 2, 0)))
        d = score_version(3, 0, ((0, 1, 2), (0, 2, 0)))
        self.assertEqual(PairedPrediction(c, d).status, 'comparable')

    def test_conflicting_record_rejected(self):
        a = VersionRecords(3, 0)
        a.add('s', [(0, 1, 1)])
        a.add('t', [(0, 1, 1)])
        with self.assertRaises(ValueError):
            a.add('u', [(0, 1, 2)])

    def test_joint_coupling_probabilities(self):
        a = score_version(4, 0, ARCS)
        b = score_version(4, 0, OTHER)
        p = PairedPrediction(a, b, seed=1)
        signatures = sorted(set(p.left_probabilities) | set(p.right_probabilities))
        total = 0.0
        for left in signatures:
            row = 0.0
            for right in signatures:
                joint = p.probability_pair(left, right)
                if left != right:
                    # Off-diagonal mass factors as a product of residuals.
                    lp = p.left_probabilities.get(left, 0.0) - min(
                        p.left_probabilities.get(left, 0.0),
                        p.right_probabilities.get(left, 0.0))
                    rp = p.right_probabilities.get(right, 0.0) - min(
                        p.right_probabilities.get(right, 0.0),
                        p.left_probabilities.get(right, 0.0))
                    self.assertLess(abs(joint - lp * rp / p.theoretical_switch_rate), 1e-12)
                else:
                    self.assertLess(abs(joint - min(
                        p.left_probabilities.get(left, 0.0),
                        p.right_probabilities.get(left, 0.0))), 1e-12)
                row += joint
            self.assertLess(abs(row - p.left_probabilities[left]), 1e-12)
            total += row
        self.assertLess(abs(total - 1), 1e-12)
        for left in signatures:
            self.assertLess(abs(p.probability_pair(left, left)
                                - min(p.left_probabilities.get(left, 0.0),
                                      p.right_probabilities.get(left, 0.0))), 1e-12)

    def test_probability_zero_outside_version(self):
        a = score_version(3, 0, ((0, 1, 2), (0, 2, 1), (1, 2, 3), (2, 1, 4)))
        b = score_version(3, 0, ((0, 1, 2), (0, 2, 1), (1, 2, 3)))
        p = PairedPrediction(a, b, seed=0)
        self.assertEqual(p.right_probability(((2, 1), (0, 2))), 0.0)
        self.assertGreater(p.left_probability(((2, 1), (0, 2))), 0.0)

    def test_seed_changes_pairs_not_rates(self):
        a = score_version(4, 0, ARCS)
        b = score_version(4, 0, OTHER)
        p1 = PairedPrediction(a, b, seed=1)
        p2 = PairedPrediction(a, b, seed=2)
        self.assertEqual(p1.theoretical_switch_rate, p2.theoretical_switch_rate)
        first = [p1.pair(n).signatures for n in range(30)]
        second = [p2.pair(n).signatures for n in range(30)]
        self.assertNotEqual(first, second)

    def test_summary_exchange_matches_records(self):
        a = score_version(4, 0, ARCS)
        b = score_version(4, 0, OTHER)
        plain = PairedPrediction(a, b, seed=31)
        exchanged = PairedPrediction(a.summary(), b.summary(), seed=31)
        self.assertEqual(exchanged.status, 'comparable')
        self.assertLess(abs(exchanged.same_tree_probability
                            - plain.same_tree_probability), 1e-15)
        self.assertLess(abs(exchanged.left.log_normalizer()
                            - plain.left.log_normalizer()), 1e-12)
        for number in range(25):
            self.assertEqual(plain.pair(number).signatures,
                             exchanged.pair(number).signatures)
        roundtrip = __import__('rootcircuit').VersionSummary.from_exchange(
            a.summary().exchange())
        again = PairedPrediction(roundtrip, b.summary(), seed=31)
        for number in range(25):
            self.assertEqual(plain.pair(number).signatures,
                             again.pair(number).signatures)

    def test_local_scores_span_shards(self):
        a = VersionRecords(3, 0, expected_shards={'root', 'inner'})
        a.add('root', [(0, 1, 1), (0, 2, 2)])
        a.add('inner', [(1, 2, 3), (2, 1, 4)])
        wanted = [((0, 1), (1, 2)), ((2, 1), (0, 2))]
        self.assertEqual(a.local_scores(wanted),
                         {wanted[0]: Fraction(4), wanted[1]: Fraction(6)})
        a.seal()
        self.assertEqual(a.exact_tree_score(wanted[0]), Fraction(4))
        self.assertEqual(a.exact_tree_score(wanted[1]), Fraction(6))

    def test_summary_hides_raw_records(self):
        a = score_version(3, 0, ((0, 1, 1), (0, 2, 1), (1, 2, 1)))
        with self.assertRaises(ValueError):
            a.summary().records
        self.assertEqual(a.summary().tree_weights().keys(),
                         a.tree_weights().keys())

    def test_claiming_then_new_records_rejected(self):
        a = VersionRecords(3, 0, expected_shards={'one', 'two'})
        a.add('one', [(0, 1, 1), (0, 2, 1)])
        b = score_version(3, 0, ((0, 1, 1), (0, 2, 1)))
        p = PairedPrediction(a, b, seed=0)
        self.assertEqual(p.status, 'pending')
        # A completed side is enough to query its probabilities alone.
        self.assertIsNotNone(p.right_probability(((0, 1), (0, 2))))
        self.assertIsNone(p.left_probability(((0, 1), (0, 2))))
        a.add('two', [(1, 2, 1)])
        self.assertEqual(p.status, 'comparable')
        p.pair(0)
        a.add('three', [(2, 1, 1)])
        with self.assertRaises(ValueError):
            p.pair(1)

    def test_more_records_before_any_claim(self):
        a = VersionRecords(3, 0, expected_shards={'one', 'two'})
        a.add('one', [(0, 1, 1), (0, 2, 1), (1, 2, 1)])
        b = score_version(3, 0, ((0, 1, 1), (0, 2, 1), (1, 2, 1)))
        p = PairedPrediction(a, b, seed=0)
        self.assertEqual(p.status, 'pending')
        a.add('two', [(2, 1, 2)])
        self.assertEqual(p.status, 'comparable')
        self.assertGreater(p.left_probability(((2, 1), (0, 2))), 0)
        self.assertEqual(p.right_probability(((2, 1), (0, 2))), 0.0)


if __name__ == '__main__':
    unittest.main()
