"""A small linear-program solver in exact rational arithmetic.

Two-phase simplex on a dense tableau of `Fraction`s, with Bland's rule, so it
cannot cycle and it returns exact answers. It is meant for the handful of
problems of Stage A (at most nine unknowns and 40 inequalities), not for speed.

    minimise  c·x   subject to  A_ub·x <= b_ub,  A_eq·x = b_eq,  x >= 0
"""
from __future__ import annotations

from fractions import Fraction

INFEASIBLE = "infeasible"
UNBOUNDED = "unbounded"
OPTIMAL = "optimal"


def _pivot(rows: list[list[Fraction]], basis: list[int], r: int, k: int) -> None:
    pivot = rows[r][k]
    rows[r] = [v / pivot for v in rows[r]]
    for i, row in enumerate(rows):
        if i != r and row[k] != 0:
            factor = row[k]
            rows[i] = [a - factor * b for a, b in zip(row, rows[r])]
    basis[r] = k


def _simplex(rows: list[list[Fraction]], basis: list[int], cost: list[Fraction],
             allowed: int) -> str:
    """Minimise `cost` over the tableau `rows` (last entry of a row is the
    right-hand side). Only the first `allowed` columns may enter the basis."""
    while True:
        # Reduced costs from the current basis.
        reduced = list(cost)
        for i, k in enumerate(basis):
            if cost[k] != 0:
                factor = cost[k]
                reduced = [a - factor * b for a, b in zip(reduced, rows[i][:-1])]
        entering = next((k for k in range(allowed) if reduced[k] < 0), None)
        if entering is None:
            return OPTIMAL
        best, leaving = None, None
        for i, row in enumerate(rows):
            if row[entering] > 0:
                ratio = row[-1] / row[entering]
                if best is None or ratio < best or (ratio == best and basis[i] < basis[leaving]):
                    best, leaving = ratio, i
        if leaving is None:
            return UNBOUNDED
        _pivot(rows, basis, leaving, entering)


def solve(c, a_ub=(), b_ub=(), a_eq=(), b_eq=()):
    """Return (status, value, x). `value` and `x` are exact, or None."""
    n = len(c)
    c = [Fraction(v) for v in c]
    constraints = [([Fraction(v) for v in row], Fraction(b), True)
                   for row, b in zip(a_ub, b_ub)]
    constraints += [([Fraction(v) for v in row], Fraction(b), False)
                    for row, b in zip(a_eq, b_eq)]
    n_slack = sum(1 for *_, is_ub in constraints if is_ub)
    m = len(constraints)
    width = n + n_slack + m          # unknowns, slacks, artificials
    rows, basis = [], []
    slack = 0
    for i, (coeffs, rhs, is_ub) in enumerate(constraints):
        row = coeffs + [Fraction(0)] * (n_slack + m)
        if is_ub:
            row[n + slack] = Fraction(1)
            slack += 1
        if rhs < 0:
            row = [-v for v in row]
            rhs = -rhs
        row[n + n_slack + i] = Fraction(1)
        rows.append(row + [rhs])
        basis.append(n + n_slack + i)

    phase1 = [Fraction(0)] * (n + n_slack) + [Fraction(1)] * m
    _simplex(rows, basis, phase1, width)
    if sum(rows[i][-1] for i, k in enumerate(basis) if k >= n + n_slack) != 0:
        return INFEASIBLE, None, None
    # Drive any artificial that is still basic (at zero) out of the basis.
    for i in range(len(rows) - 1, -1, -1):
        if basis[i] >= n + n_slack:
            k = next((k for k in range(n + n_slack) if rows[i][k] != 0), None)
            if k is None:
                del rows[i], basis[i]     # a redundant constraint
            else:
                _pivot(rows, basis, i, k)

    phase2 = c + [Fraction(0)] * (n_slack + m)
    status = _simplex(rows, basis, phase2, n + n_slack)
    if status == UNBOUNDED:
        return UNBOUNDED, None, None
    x = [Fraction(0)] * n
    for i, k in enumerate(basis):
        if k < n:
            x[k] = rows[i][-1]
    return OPTIMAL, sum(ci * xi for ci, xi in zip(c, x)), x


def feasible(x, a_ub=(), b_ub=(), a_eq=(), b_eq=()) -> bool:
    """Exact check of a point against every constraint."""
    if any(v < 0 for v in x):
        return False
    for row, b in zip(a_ub, b_ub):
        if sum(Fraction(a) * v for a, v in zip(row, x)) > Fraction(b):
            return False
    for row, b in zip(a_eq, b_eq):
        if sum(Fraction(a) * v for a, v in zip(row, x)) != Fraction(b):
            return False
    return True


def value_range(k: int, n: int, a_ub=(), b_ub=(), a_eq=(), b_eq=()):
    """Smallest and largest value of unknown `k`, or None if no point is feasible.

    Both ends are checked again against every constraint.
    """
    ends = []
    for sign in (1, -1):
        c = [0] * n
        c[k] = sign
        status, value, x = solve(c, a_ub, b_ub, a_eq, b_eq)
        if status == INFEASIBLE:
            return None
        if status == UNBOUNDED:
            ends.append(None)
            continue
        if not feasible(x, a_ub, b_ub, a_eq, b_eq):
            raise ArithmeticError("the simplex returned a point that is not feasible")
        ends.append(sign * value)
    return tuple(ends)
