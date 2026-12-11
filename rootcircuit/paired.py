"""Maximal fixed-root coupling of two scoring versions of one graph.

The two versions may allow different arc sets.  Each version enumerates its
own legal trees inside the existing enumeration budget, and its tree weights
come from the exact received arc records rather than the displayed float tree
score.  When both versions are complete and have at least one legal tree, the
predictor reports the maximal same-tree probability

    sum_T min(P_left(T), P_right(T))

and samples one tree pair per claimed sample number.  Sampling uses the
maximal coupling: the shared mass ``min(P_left(T), P_right(T))`` is placed on
the diagonal and the residual masses are coupled independently off the
diagonal, so each side keeps its own marginal and no coupling can make a pair
agree more often.

Sample numbers are independent: their uniform draws are derived from the seed
and the number itself, so shard boundaries, packet order and the order in
which numbers are claimed cannot change a number's tree pair.
"""
import bisect
from dataclasses import dataclass
from decimal import Decimal, localcontext
import hashlib

from .versions import VersionRecords, VersionSummary

_PRECISION = 80


def _check_seed(seed):
    if seed is None:
        return 0
    if type(seed) is int:
        if seed < 0:
            raise ValueError('seed must be nonnegative')
        return seed
    if isinstance(seed, (str, bytes)):
        return seed
    raise ValueError('seed must be an integer, string or bytes')


def _seed_bytes(seed):
    if type(seed) is int:
        return b'i' + str(seed).encode('ascii')
    if isinstance(seed, str):
        return b's' + seed.encode('utf-8')
    return b'b' + bytes(seed)


def _number_bytes(number):
    if type(number) is int and number >= 0:
        return b'i' + str(number).encode('ascii')
    if isinstance(number, str):
        return b's' + number.encode('utf-8')
    if isinstance(number, bytes):
        return b'b' + bytes(number)
    raise ValueError('sample numbers are nonnegative integers, strings or bytes')


def _uniform(seed, number, label):
    """A reproducible draw in ``[0, 1)`` fixed by seed, number and slot only."""
    payload = _seed_bytes(seed) + b'|' + _number_bytes(number) + b'|' + label
    digest = hashlib.sha256(payload).digest()
    with localcontext() as context:
        context.prec = _PRECISION
        return Decimal(int.from_bytes(digest[:8], 'big')) / Decimal(1 << 64)


def _sort_key(number):
    if type(number) is int:
        return 0, number, b''
    return 1, 0, _number_bytes(number)


@dataclass(frozen=True)
class _Table:
    """Cumulative probability boundaries over the unit interval."""

    signatures: tuple
    boundaries: tuple


def _table(entries, total):
    """Build a lookup table from ``(signature, probability)`` entries."""
    if total <= 0 or not entries:
        return None
    signatures = []
    boundaries = []
    running = Decimal(0)
    for signature, value in entries:
        if value <= 0:
            continue
        running += value / total
        signatures.append(signature)
        boundaries.append(min(Decimal(1), running))
    if not signatures:
        return None
    boundaries[-1] = Decimal(1)
    return _Table(tuple(signatures), tuple(boundaries))


def _pick(table, value):
    """Pick the tree whose cumulative interval contains ``value``."""
    index = bisect.bisect_right(table.boundaries, value)
    if index == len(table.boundaries):
        index -= 1
    return table.signatures[index]


@dataclass(frozen=True)
class TreePair:
    """One claimed sample number with the tree from each version."""

    number: object
    left: object
    right: object

    @property
    def signatures(self):
        return self.left.signature, self.right.signature

    @property
    def trees(self):
        """The pair as ``(left_tree, right_tree)``."""
        return self.left, self.right

    def __iter__(self):
        return iter((self.left, self.right))

    def __len__(self):
        return 2

    @property
    def switched(self):
        return self.left.signature != self.right.signature

    @property
    def same_tree(self):
        return not self.switched


class PairedPrediction:
    """Paired fixed-root predictions for two record collections.

    Versions may still be collecting records when the predictor is built;
    adding further packets or completing a version is picked up automatically
    on the next query.  The predictor itself never needs the raw records from
    the other side: a completed :class:`VersionRecords` can hand over a
    :class:`VersionSummary` with tree identities, local tree weights and the
    aggregate log-normalizer instead.
    """

    def __init__(self, left, right, *, seed=0):
        if not isinstance(left, (VersionRecords, VersionSummary)) or not isinstance(
                right, (VersionRecords, VersionSummary)):
            raise ValueError('paired prediction needs version records')
        if (left.count, left.root) != (right.count, right.root):
            raise ValueError('versions disagree on node count or root')
        self.left = left
        self.right = right
        self.seed = _check_seed(seed)
        self._claims = {}
        self._seen = None
        self._reset()

    def _reset(self):
        self._status = 'pending'
        self._same = None
        self._left_trees = {}
        self._right_trees = {}
        self._left_probabilities = {}
        self._right_probabilities = {}
        self._shared = None
        self._left_residual = None
        self._right_residual = None

    # -- incremental preparation -----------------------------------------
    def sync(self):
        """Rebuild the coupling when either version's records changed."""
        seen = (self.left.version, self.right.version)
        if seen != self._seen:
            if self._claims:
                # A number's pair is a promise; changing the version inputs
                # mid-stream would silently break it.  Versions must be
                # complete before sampling starts.
                raise ValueError('version records changed after sampling began')
            self._prepare()
            self._seen = seen
        return self

    def _prepare(self):
        self._reset()
        if not (self.left.ready and self.right.ready):
            return
        left_weights = self.left.tree_weights()
        right_weights = self.right.tree_weights()
        if not left_weights or not right_weights:
            self._status = 'incomparable'
            return
        self._left_trees = {signature: held.tree
                            for signature, held in left_weights.items()}
        self._right_trees = {signature: held.tree
                             for signature, held in right_weights.items()}
        left_probabilities = self.left.exact_probabilities()
        right_probabilities = self.right.exact_probabilities()
        self._left_probabilities = left_probabilities
        self._right_probabilities = right_probabilities
        with localcontext() as context:
            context.prec = _PRECISION
            shared_mass = []
            left_residual = []
            right_residual = []
            for signature in sorted(left_probabilities):
                value = left_probabilities[signature]
                other = right_probabilities.get(signature)
                shared = Decimal(0) if other is None else min(value, other)
                if shared > 0:
                    shared_mass.append((signature, shared))
                if value - shared > 0:
                    left_residual.append((signature, value - shared))
            for signature in sorted(right_probabilities):
                value = right_probabilities[signature]
                other = left_probabilities.get(signature)
                shared = Decimal(0) if other is None else min(value, other)
                if value - shared > 0:
                    right_residual.append((signature, value - shared))
            same = min(Decimal(1), sum((value for _, value in shared_mass),
                                       Decimal(0)))
            if not left_residual or not right_residual:
                # The residual supports coincide, so the exact same-tree mass
                # is the whole unit even if Decimal summation rounded below 1.
                same = Decimal(1)
                left_residual = []
                right_residual = []
            self._same = same
            self._shared = _table(shared_mass, same)
            self._left_residual = _table(left_residual, Decimal(1) - same)
            self._right_residual = _table(right_residual, Decimal(1) - same)
        self._status = 'comparable'

    # -- completed-version status ----------------------------------------
    @property
    def status(self):
        self.sync()
        return self._status

    @property
    def comparable(self):
        return self.status == 'comparable'

    def probability(self, side, signature):
        """Probability of one tree identity, or ``None`` while pending.

        A version that is complete but whose allowed arcs do not contain the
        identity reports probability zero.  A version whose records have not
        all arrived reports ``None`` so the caller can wait.
        """
        version = self._side(side)
        if not version.ready:
            return None
        if not version.tree_weights():
            return 0.0
        exact = version.exact_probabilities().get(tuple(signature))
        return 0.0 if exact is None else float(exact)

    def left_probability(self, signature):
        return self.probability('left', signature)

    def right_probability(self, signature):
        return self.probability('right', signature)

    def _side(self, side):
        if side in ('left', 'a', 'old', 'base', 0):
            return self.left
        if side in ('right', 'b', 'new', 'variant', 1):
            return self.right
        raise ValueError('unknown version side')

    @property
    def same_tree_probability(self):
        """Maximal achievable probability that both versions return one tree."""
        self.sync()
        return None if self._same is None else float(self._same)

    @property
    def maximal_same_tree_probability(self):
        return self.same_tree_probability

    @property
    def theoretical_switch_rate(self):
        """Unavoidable switch probability under the maximal coupling."""
        self.sync()
        return None if self._same is None else float(1 - self._same)

    @property
    def unavoidable_switch_rate(self):
        return self.theoretical_switch_rate

    @property
    def expected_switch_rate(self):
        return self.theoretical_switch_rate

    @property
    def left_probabilities(self):
        self.sync()
        return {signature: float(value)
                for signature, value in self._left_probabilities.items()}

    @property
    def right_probabilities(self):
        self.sync()
        return {signature: float(value)
                for signature, value in self._right_probabilities.items()}

    # -- sampling ---------------------------------------------------------
    def _require_comparable(self):
        self.sync()
        if self._status == 'pending':
            raise ValueError('paired prediction is pending version records')
        if self._status == 'incomparable':
            raise ValueError('versions are not comparable: no legal tree')

    def pair(self, number):
        """Return the tree pair for one sample number, claiming it once."""
        self._require_comparable()
        held = self._claims.get(number)
        if held is None:
            held = self._make_pair(number)
            self._claims[number] = held
        return held

    def sample(self, number):
        return self.pair(number)

    def claim(self, numbers):
        """Claim several numbers; re-claiming returns the same pairs."""
        return [self.pair(number) for number in numbers]

    def deliver(self, numbers):
        return self.claim(numbers)

    def _make_pair(self, number):
        with localcontext() as context:
            context.prec = _PRECISION
            if self._left_residual is None:
                # Only shared mass exists; both sides must agree.
                signature = _pick(self._shared, _uniform(self.seed, number, b'0'))
                return TreePair(number, self._left_trees[signature],
                                self._right_trees[signature])
            shared_draw = _uniform(self.seed, number, b'0')
            if shared_draw < self._same:
                signature = _pick(self._shared, shared_draw / self._same)
                return TreePair(number, self._left_trees[signature],
                                self._right_trees[signature])
            left = _pick(self._left_residual, _uniform(self.seed, number, b'L'))
            right = _pick(self._right_residual, _uniform(self.seed, number, b'R'))
        return TreePair(number, self._left_trees[left], self._right_trees[right])

    def probability_pair(self, left_signature, right_signature):
        """Joint probability of one pair under the maximal coupling."""
        self._require_comparable()
        left = tuple(left_signature)
        right = tuple(right_signature)
        with localcontext() as context:
            context.prec = _PRECISION
            left_value = self._left_probabilities.get(left, Decimal(0))
            right_value = self._right_probabilities.get(right, Decimal(0))
            left_shared = min(left_value, self._right_probabilities.get(
                left, Decimal(0)))
            right_shared = min(right_value, self._left_probabilities.get(
                right, Decimal(0)))
            shared = left_shared if left == right else Decimal(0)
            total = Decimal(1) - self._same
            if total <= 0:
                return float(shared)
            remainder = (left_value - left_shared) * (right_value - right_shared)
            return float(shared + remainder / total)

    # -- reporting --------------------------------------------------------
    def report(self):
        """Separate theoretical and actually claimed switch statistics."""
        self.sync()
        if self._status != 'comparable':
            return {'status': self._status,
                    'theoretical_switch_rate': None,
                    'observed_switch_rate': None,
                    'theoretical_rate': None,
                    'observed_rate': None,
                    'claimed': 0,
                    'switched': 0,
                    'same_tree_probability': None}
        claimed = len(self._claims)
        switched = sum(pair.switched for pair in self._claims.values())
        theoretical = float(1 - self._same)
        observed = None if claimed == 0 else switched / claimed
        return {'status': self._status,
                'theoretical_switch_rate': theoretical,
                'observed_switch_rate': observed,
                'theoretical_rate': theoretical,
                'observed_rate': observed,
                'claimed': claimed,
                'switched': switched,
                'same_tree_probability': float(self._same)}

    @property
    def claimed_numbers(self):
        """The distinct sample numbers that have been claimed, in stable order."""
        return tuple(sorted(self._claims, key=_sort_key))

    @property
    def pairs(self):
        return tuple(self._claims[number] for number in self.claimed_numbers)


def paired_prediction(source, left, right, *, seed=0, limit=20_000):
    """Build a predictor from a graph shape and two record collections.

    ``source`` is an :class:`ArcGraph` or a ``(count, root)`` pair; ``left``
    and ``right`` are :class:`VersionRecords`, :class:`VersionSummary`,
    :class:`ArcGraph` instances of the same shape, or iterables of
    ``(source, target, score)`` records for the two versions.
    """
    if isinstance(source, (VersionRecords, VersionSummary)):
        raise ValueError('pass one version through each record argument')
    if hasattr(source, 'count') and hasattr(source, 'root'):
        count, root = source.count, source.root
    else:
        try:
            count, root = source
        except (TypeError, ValueError) as error:
            raise ValueError('invalid graph shape') from error
    from .versions import score_version
    versions = []
    for records in (left, right):
        if isinstance(records, (VersionRecords, VersionSummary)):
            versions.append(records)
        elif hasattr(records, 'arcs') and hasattr(records, 'count'):
            if (records.count, records.root) != (count, root):
                raise ValueError('versions disagree on node count or root')
            version = VersionRecords(count, root, limit=limit)
            version.add(('graph',),
                        ((a.source, a.target, a.score) for a in records.arcs))
            version.seal()
            versions.append(version)
        else:
            versions.append(score_version(count, root, records, limit=limit))
    return PairedPrediction(versions[0], versions[1], seed=seed)


paired_predict = paired_prediction
pair_predictions = paired_prediction


@dataclass(frozen=True)
class PairedReport:
    """Result of sampling a batch of numbers plus its separated statistics."""

    pairs: tuple
    report: dict

    @property
    def theoretical_switch_rate(self):
        return self.report['theoretical_switch_rate']

    @property
    def observed_switch_rate(self):
        return self.report['observed_switch_rate']

    @property
    def switched(self):
        return self.report['switched']

    @property
    def claimed(self):
        return self.report['claimed']


def sample_pairs(prediction, numbers):
    """Claim ``numbers`` and return their pairs with a fresh report.

    Numbers already claimed keep their original pair; only the delivered,
    deduplicated set contributes to the observed denominator.
    """
    if not isinstance(prediction, PairedPrediction):
        raise ValueError('sample_pairs needs a paired prediction')
    pairs = tuple(prediction.claim(numbers))
    return PairedReport(pairs, prediction.report())


sample_trees = sample_pairs
sample_numbers = sample_pairs
