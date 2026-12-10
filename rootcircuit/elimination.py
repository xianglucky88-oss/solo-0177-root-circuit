from decimal import Decimal


def det_inverse(matrix):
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
