from decimal import Decimal


def _gauss_jordan(matrix, *, log_determinant):
    n = len(matrix)
    a = [list(row) + [Decimal(i == j) for j in range(n)] for i, row in enumerate(matrix)]
    determinant = Decimal(1)
    log_abs_det = Decimal(0)
    for i in range(n):
        pivot = max(range(i, n), key=lambda j: abs(a[j][i]))
        if not a[pivot][i]:
            raise ArithmeticError('rooted Laplacian is numerically singular')
        if pivot != i:
            a[i], a[pivot] = a[pivot], a[i]
            determinant = -determinant
        value = a[i][i]
        determinant *= value
        log_abs_det += abs(value).ln()
        a[i] = [v / value for v in a[i]]
        for j in range(n):
            if j != i and (factor := a[j][i]):
                a[j] = [v - factor * u for v, u in zip(a[j], a[i])]
    inverse = [row[n:] for row in a]
    if log_determinant:
        return log_abs_det, inverse
    return determinant, inverse


def det_inverse(matrix):
    return _gauss_jordan(matrix, log_determinant=False)


def log_det_inverse(matrix):
    """Return ``(log |det(matrix)|, inverse)``.

    Accumulating the logarithms of the elimination pivots keeps the
    determinant in log space, so score spans near the input limits can
    produce weights far below the Decimal exponent range without
    underflowing the determinant itself.
    """
    return _gauss_jordan(matrix, log_determinant=True)
