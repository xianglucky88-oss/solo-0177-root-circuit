"""Exact scored arc records for one scoring version of a fixed-root graph.

A :class:`VersionRecords` keeps the raw arc-score records on the holding
side.  Only complete versions expose tree weights, tree probabilities and
tree identities to the paired predictor.  Scores may be given as ``int``,
``float``, ``Decimal``, ``Fraction`` or decimal strings; the original record
is kept as an exact rational, so differences that disappear when float tree
scores are displayed are still available to the probability reference.

The probability query keeps the support of the single-version query: at most
32 nodes, at most 12 log units of score spread per destination, and the
existing enumeration budget.
"""
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
from math import isfinite

from .enumeration import enumerate_trees
from .graph import graph
from .masks import ArcMask
from .tree import Tree

_MAX_SCORE = 1_000_000
_MAX_NODES = 96
_MAX_PROBABILITY_NODES = 32
_MAX_LOG_SPREAD = 12
# Far below the 1e-10 acceptance tolerance while keeping large supports fast.
_PRECISION = 100


def exact_score(value):
    """Return the exact rational carried by a received arc-score record."""
    if type(value) is bool:
        raise ValueError('invalid arc score')
    if isinstance(value, Fraction):
        result = value
    elif type(value) is int:
        result = Fraction(value)
    elif isinstance(value, float):
        if not isfinite(value):
            raise ValueError('invalid arc score')
        result = Fraction.from_float(value)
    elif isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError('invalid arc score')
        result = Fraction(value)
    elif isinstance(value, str):
        try:
            parsed = Decimal(value)
        except ArithmeticError as error:
            raise ValueError('invalid arc score') from error
        if not parsed.is_finite():
            raise ValueError('invalid arc score')
        result = Fraction(parsed)
    else:
        raise ValueError('invalid arc score')
    if abs(result) > _MAX_SCORE:
        raise ValueError('invalid arc score')
    return result


def _check_endpoint(value, count, name):
    if type(value) is not int or not 0 <= value < count:
        raise ValueError(f'invalid {name}')


def _decimal(value):
    """Convert a rational to ``Decimal`` at the caller's context precision."""
    if isinstance(value, Fraction):
        return Decimal(value.numerator) / Decimal(value.denominator)
    return Decimal(value)


@dataclass(frozen=True)
class TreeWeight:
    """One legal tree with its displayed and exact received-arc score."""

    tree: Tree
    exact_score: Fraction

    @property
    def signature(self):
        return self.tree.signature


class VersionRecords:
    """Raw arc-score records for one version, optionally collected by shard.

    ``expected_shards`` names the shards that must be seen before the version
    is complete.  Without it, call :meth:`seal` once all records have arrived.
    Re-delivering an identical record is idempotent; two different scores for
    the same arc are rejected.  Shard names, shard boundaries and packet order
    have no influence on the resulting records.
    """

    def __init__(self, count, root, *, limit=20_000, expected_shards=None):
        if (type(count) is not int or not 1 <= count <= _MAX_NODES
                or type(root) is not int or not 0 <= root < count):
            raise ValueError('invalid node count or root')
        if type(limit) is not int or limit < 1:
            raise ValueError('invalid enumeration budget')
        self.count = count
        self.root = root
        self.limit = limit
        self._records = {}
        self._shards = set()
        self._sealed = False
        self._expected = None if expected_shards is None else frozenset(expected_shards)
        self._trees = None
        self._exact_probabilities = None
        self._version = 0
        self._probability_support_checked = False

    @classmethod
    def from_graph(cls, source, *, limit=20_000):
        """Hold every raw record of an :class:`ArcGraph` as one sealed shard."""
        result = cls(source.count, source.root, limit=limit)
        result.add(('graph',), ((a.source, a.target, a.score) for a in source.arcs))
        result.seal()
        return result

    # -- collection -------------------------------------------------------
    def add(self, shard, records):
        """Add one delivered packet of ``(source, target, score)`` records."""
        if self._sealed:
            raise ValueError('version already sealed')
        try:
            hash(shard)
        except TypeError as error:
            raise ValueError('invalid shard identity') from error
        changed = shard not in self._shards
        self._shards.add(shard)
        for record in records:
            try:
                source, target, score = record
            except (TypeError, ValueError) as error:
                raise ValueError('invalid arc record') from error
            _check_endpoint(source, self.count, 'arc source')
            _check_endpoint(target, self.count, 'arc target')
            if source == target or target == self.root:
                raise ValueError('invalid or duplicate arc')
            exact = exact_score(score)
            key = source, target
            prior = self._records.get(key)
            if prior is None:
                self._records[key] = exact
                changed = True
            elif prior != exact:
                raise ValueError('conflicting arc score')
        if changed:
            self._trees = None
            self._exact_probabilities = None
            self._probability_support_checked = False
            self._version += 1

    def seal(self):
        """Declare that no further records will be delivered."""
        if not self._sealed:
            self._sealed = True
            self._version += 1

    @property
    def ready(self):
        """Whether every expected shard has arrived (or the version is sealed)."""
        return self._sealed or (self._expected is not None
                                and self._expected <= self._shards)

    @property
    def records(self):
        """Read-only copy of the held raw records as exact rationals."""
        return dict(self._records)

    @property
    def shards(self):
        return frozenset(self._shards)

    @property
    def version(self):
        """Counter bumped whenever held records or completeness change."""
        return self._version

    def _display_graph(self):
        return graph(self.count, self.root,
                     ((source, target, float(score))
                      for (source, target), score in sorted(self._records.items())))

    def _check_probability_support(self):
        if self._probability_support_checked:
            return
        if self.count > _MAX_PROBABILITY_NODES:
            raise ValueError('partition supports up to 32 nodes')
        highest = {}
        lowest = {}
        for (_, target), score in self._records.items():
            highest[target] = max(highest.get(target, score), score)
            lowest[target] = min(lowest.get(target, score), score)
        if any(highest[t] - lowest[t] > _MAX_LOG_SPREAD for t in highest):
            raise ValueError('partition supports at most 12 log units per destination')
        self._probability_support_checked = True

    # -- completed-version queries ---------------------------------------
    def tree_weights(self):
        """Map each legal tree identity to its displayed and exact score."""
        if not self.ready:
            raise ValueError('version records are not complete')
        if self._trees is None:
            by_key = self._records
            found = {}
            for candidate in enumerate_trees(self._display_graph(),
                                             ArcMask(), limit=self.limit):
                signature = candidate.signature
                exact = sum((by_key[key] for key in signature), Fraction())
                found[signature] = TreeWeight(candidate, exact)
            self._trees = found
        return dict(self._trees)

    def exact_probabilities(self):
        """Exponential-weight probabilities by tree identity as ``Decimal``."""
        if not self.ready:
            raise ValueError('version records are not complete')
        if self._exact_probabilities is None:
            self._check_probability_support()
            weights = self.tree_weights()
            if not weights:
                raise ValueError('no allowed spanning tree')
            with localcontext() as context:
                context.prec = _PRECISION
                center = max(weight.exact_score for weight in weights.values())
                scaled = {signature: _decimal(weight.exact_score - center).exp()
                          for signature, weight in weights.items()}
                volume = sum(scaled.values(), Decimal(0))
                self._exact_probabilities = {signature: value / volume
                                             for signature, value in scaled.items()}
        return dict(self._exact_probabilities)

    def probabilities(self):
        """Tree probabilities keyed by tree identity (``float`` values)."""
        return {signature: float(value)
                for signature, value in self.exact_probabilities().items()}

    def log_normalizer(self):
        """Natural log of the exact exponential-weight partition."""
        if not self.ready:
            raise ValueError('version records are not complete')
        self._check_probability_support()
        weights = self.tree_weights()
        if not weights:
            raise ValueError('no allowed spanning tree')
        with localcontext() as context:
            context.prec = _PRECISION
            center = max(weight.exact_score for weight in weights.values())
            volume = sum((_decimal(weight.exact_score - center).exp()
                          for weight in weights.values()), Decimal(0))
            return float(_decimal(center) + volume.ln())

    def tree(self, signature):
        """Return the displayed tree for a legal identity, else ``None``."""
        held = self.tree_weights().get(tuple(signature))
        return None if held is None else held.tree

    def exact_tree_score(self, signature):
        """Exact received-arc score for a legal identity, else ``None``."""
        held = self.tree_weights().get(tuple(signature))
        return None if held is None else held.exact_score

    def local_scores(self, signatures):
        """Exact held-record contribution for each requested tree identity.

        This is the local weight a holder may exchange instead of the raw
        records; a tree whose necessary arcs span several shards is complete
        once all relevant shards have been added.
        """
        result = {}
        for signature in signatures:
            signature = tuple(signature)
            result[signature] = sum((self._records.get(key, Fraction())
                                     for key in signature), Fraction())
        return result

    def summary(self):
        """Exchangeable tree weights and aggregate probabilities.

        The raw arc records stay on this side; the summary carries only tree
        identities, their exact local weights and the aggregate distribution.
        """
        if not self.ready:
            raise ValueError('version records are not complete')
        weights = self.tree_weights()
        probabilities = self.exact_probabilities()
        return VersionSummary(self.count, self.root,
                              ((signature, held.tree, held.exact_score,
                                probabilities[signature])
                               for signature, held in weights.items()),
                              version=self.version)


def _tree_from_signature(signature, score):
    """Rebuild a display tree from an exchanged identity and total score."""
    from .arc import Arc
    arcs = tuple(sorted((Arc(source, target, 0.0) for source, target in signature),
                        key=lambda a: a.target))
    return Tree(arcs, float(score))


class VersionSummary:
    """A completed version exchanged as tree weights plus aggregates.

    A holder may keep its raw arc records private and hand over only this
    summary: each legal tree's identity, its exact local weight and its
    probability, plus the aggregate log-normalizer.  The summary behaves like
    a completed :class:`VersionRecords` for paired prediction.
    """

    def __init__(self, count, root, entries=(), *, version=0, log_normalizer=None):
        if (type(count) is not int or not 1 <= count <= _MAX_NODES
                or type(root) is not int or not 0 <= root < count):
            raise ValueError('invalid node count or root')
        self.count = count
        self.root = root
        self.version = version
        self._trees = {}
        self._probabilities = {}
        for signature, tree, exact, probability in entries:
            signature = tuple(tuple(key) for key in signature)
            if tree is None:
                tree = _tree_from_signature(signature, exact)
            elif tuple(tree.signature) != signature:
                raise ValueError('tree identity does not match its signature')
            exact = exact if isinstance(exact, Fraction) else Fraction(exact)
            probability = (probability if isinstance(probability, Decimal)
                           else Decimal(str(probability)))
            self._trees[signature] = TreeWeight(tree, exact)
            self._probabilities[signature] = probability
        self._log_normalizer = log_normalizer

    @property
    def ready(self):
        return True

    @property
    def records(self):
        raise ValueError('raw arc records stay with the holder')

    def tree_weights(self):
        return dict(self._trees)

    def exact_probabilities(self):
        return dict(self._probabilities)

    def probabilities(self):
        return {signature: float(value)
                for signature, value in self._probabilities.items()}

    def tree(self, signature):
        held = self._trees.get(tuple(map(tuple, signature)))
        return None if held is None else held.tree

    def exact_tree_score(self, signature):
        held = self._trees.get(tuple(map(tuple, signature)))
        return None if held is None else held.exact_score

    def log_normalizer(self):
        if self._log_normalizer is not None:
            return float(self._log_normalizer)
        if not self._probabilities:
            raise ValueError('no allowed spanning tree')
        with localcontext() as context:
            context.prec = _PRECISION
            signature, probability = next(iter(self._probabilities.items()))
            score = _decimal(self._trees[signature].exact_score)
            return float(score - probability.ln())

    def exchange(self):
        """A plain-data payload other holders can rebuild the summary from."""
        return {
            'count': self.count,
            'root': self.root,
            'log_normalizer': repr(self.log_normalizer()),
            'trees': [
                {'signature': [list(key) for key in signature],
                 'exact_score': str(self._trees[signature].exact_score),
                 'probability': str(self._probabilities[signature])}
                for signature in sorted(self._trees)
            ],
        }

    @classmethod
    def from_exchange(cls, payload):
        try:
            count = payload['count']
            root = payload['root']
            trees = payload['trees']
            normalizer = payload.get('log_normalizer')
        except (TypeError, KeyError) as error:
            raise ValueError('invalid version summary payload') from error
        entries = []
        for item in trees:
            try:
                signature = tuple(tuple(key) for key in item['signature'])
                exact = Fraction(item['exact_score'])
                probability = Decimal(item['probability'])
            except (TypeError, KeyError, ValueError, ArithmeticError) as error:
                raise ValueError('invalid version summary tree') from error
            entries.append((signature, None, exact, probability))
        return cls(count, root, entries,
                   log_normalizer=None if normalizer is None else Decimal(normalizer))


def score_version(count, root, records, *, limit=20_000):
    """Build a complete version from one iterable of raw arc records."""
    result = VersionRecords(count, root, limit=limit)
    result.add('all', records)
    result.seal()
    return result
