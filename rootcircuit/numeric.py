"""Numerical helpers that retain quantities near the precision boundary."""
from decimal import Decimal

HALF = Decimal('0.5')
ONE = Decimal(1)


def log1p_exact(value):
    """ln(1 + value), exact even when ``value`` is too small to change ``1 + value``.

    The standard ``(1 + value).ln()`` loses any ``value`` whose magnitude is below the
    working precision of one. When that happens the Taylor expansion converges in a
    couple of terms because ``value`` is tiny; for larger values the direct logarithm
    is both exact and fast.
    """
    if value <= Decimal(-1):
        raise ValueError('log1p domain error')
    direct = ONE + value
    if direct != ONE:
        # The correction survives ordinary arithmetic, so the direct log is exact.
        return direct.ln()
    # ``value`` is below the resolution of one: (1 + value) rounds to one. The series
    # ln(1+x) = x - x^2/2 + ... terminates almost immediately for such tiny x.
    total = Decimal(0)
    term = value
    degree = 1
    sign = 1
    while True:
        addend = term / degree
        if addend == 0:
            break
        total += sign * addend
        term *= value
        degree += 1
        sign = -sign
    return total


def ln_determinant(determinant):
    """Natural log of a positive weight-shifted determinant.

    Shifting each destination by its best arc score centers the determinant near one,
    so its logarithm is the small correction ``ln(1 + residual)``. Computing that
    correction with the exact log1p preserves weak-tree contributions that a direct
    ``determinant.ln()`` would round to zero. Determinants away from one use the direct
    logarithm, which is well conditioned there.
    """
    if determinant <= 0 or not determinant.is_finite():
        raise ArithmeticError('non-positive partition determinant')
    if HALF <= determinant < Decimal(2):
        return log1p_exact(determinant - ONE)
    return determinant.ln()
