from decimal import Decimal, localcontext

# Every non-root node must keep at least one usable incoming branch. The weakest
# float64-distinguishable probability is around 1e-308, i.e. a log gap near 709.
# Working at ~512 significant digits keeps any float-visible residual inside the
# determinant instead of flushing it against an order-one leading term. Wider
# precision is only reached when a degraded pivot forces another pass.
BASE_PRECISION = 512
MAX_PRECISION = 4096
# Scores stay within +/- 1e6, so normalized weights span roughly e^2e6. The exponent
# window must be wide enough to hold them without silently flushing to zero.
EXPONENT_WINDOW = 9_999_999
# Additional guard digits applied once a factorization looks structurally invalid.
ESCALATION = 1024


def _eliminate(matrix):
    n = len(matrix)
    a = [list(row) + [Decimal(i == j) for j in range(n)] for i, row in enumerate(matrix)]
    determinant = Decimal(1)
    for i in range(n):
        pivot = max(range(i, n), key=lambda j: abs(a[j][i]))
        if not a[pivot][i]:
            raise ArithmeticError('rooted Laplacian is numerically singular')
        if pivot != i:
            a[i], a[pivot] = a[pivot], a[i]
            determinant = -determinant
        value = a[i][i]
        determinant *= value
        a[i] = [v / value for v in a[i]]
        for j in range(n):
            if j != i and (factor := a[j][i]):
                a[j] = [v - factor * u for v, u in zip(a[j], a[i])]
    return determinant, [row[n:] for row in a]


def _structurally_valid(determinant, inverse):
    # A rooted directed Laplacian of a feasible graph is a nonsingular M-matrix: its
    # determinant is strictly positive and every diagonal cofactor (inverse diagonal)
    # is positive. A sign flip after round-off means the factorization lost the
    # residual and must be retried at higher precision rather than trusted.
    if determinant <= 0 or not determinant.is_finite():
        return False
    return all(row[i] > 0 and row[i].is_finite() for i, row in enumerate(inverse))


def _resolved(matrix, precision):
    with localcontext() as context:
        context.prec = precision
        context.Emax = EXPONENT_WINDOW
        context.Emin = -EXPONENT_WINDOW
        scaled = [[Decimal(value) for value in row] for row in matrix]
        determinant, inverse = _eliminate(scaled)
        if not _structurally_valid(determinant, inverse):
            raise ArithmeticError('rooted Laplacian factorization lost precision')
        return determinant, inverse


def det_inverse(matrix):
    """Determinant and inverse of the rooted Laplacian, with precision escalation.

    A collapsed pivot, a non-positive determinant or a non-positive inverse diagonal
    means the current precision cannot resolve a near-cancellation from very weak
    candidate arcs. The factorization is retried at higher precision until the
    M-matrix structure is recovered or the precision ceiling is reached.
    """
    precision = BASE_PRECISION
    while True:
        try:
            return _resolved(matrix, precision)
        except ArithmeticError:
            if precision >= MAX_PRECISION:
                raise ArithmeticError('rooted Laplacian is numerically singular')
            precision = min(MAX_PRECISION, precision + ESCALATION)
