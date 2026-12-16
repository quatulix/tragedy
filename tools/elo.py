"""Batch Elo estimates for small round-robin tournaments, using only the standard library."""

import math


_SCALE = 400 / math.log(10)  # Elo points per natural log-odds unit
_PRECISION = (_SCALE / 300) ** 2


def _factor(matrix):
    """Cholesky factor of a positive definite matrix."""
    lower = []
    for i, row in enumerate(matrix):
        values = []
        for j in range(i):
            product = sum(a * b for a, b in zip(values, lower[j]))
            values.append((row[j] - product) / lower[j][j])
        values.append(math.sqrt(row[i] - sum(x * x for x in values)))
        lower.append(values)
    return lower


def _solve(lower, rhs):
    """Solve (lower @ lower.T) x = rhs by forward and backward substitution."""
    x = []
    for row, b in zip(lower, rhs):
        x.append((b - sum(a * v for a, v in zip(row, x))) / row[-1])
    for i in reversed(range(len(x))):
        x[i] = (x[i] - sum(lower[j][i] * x[j] for j in range(i + 1, len(x)))) / lower[i][i]
    return x


def _fit(size, pairs):
    # Work in log-odds units relative to 1500. The independent prior keeps
    # the curvature positive even for unbeaten or disconnected players.
    x = [0.0] * size
    for _ in range(100):
        gradient = [_PRECISION * value for value in x]
        hessian = [[0.0] * size for _ in x]
        for i in range(size):
            hessian[i][i] = _PRECISION
        for (i, j), (count, points) in pairs:
            p = 1 / (1 + math.exp(x[j] - x[i]))
            error = count * p - points
            weight = count * p * (1 - p)
            gradient[i] += error
            gradient[j] -= error
            hessian[i][i] += weight
            hessian[j][j] += weight
            hessian[i][j] -= weight
            hessian[j][i] -= weight
        lower = _factor(hessian)
        step = _solve(lower, gradient)
        if max(map(abs, step)) < 1e-10:
            return x, lower
        # Bound the change in each pair's log odds during a Newton step.
        divisor = max(1.0, max(step) - min(step))
        x = [value - delta / divisor for value, delta in zip(x, step)]
    raise ArithmeticError("Batch Elo fit did not converge")


def ratings(names, games):
    """Fit Elo ratings to (left, right, left_score) triples in any order.

    The expected left score is 1 / (1 + 10 ** ((right_elo - left_elo) / 400)).
    Maximize the fractional Bernoulli log likelihood (draw = 0.5) with
    independent Normal(1500, 300²) priors. Counts include only supplied games.
    The returned se is the local posterior standard deviation in Elo points
    from inverse curvature projected onto deviations from the field mean.
    It assumes independent games and does not model map or matchup effects.
    """
    if isinstance(names, str):
        raise ValueError("Provide a collection of player names")
    names = list(names)
    size = len(names)
    if (size < 2 or any(not isinstance(name, str) or not name.strip() for name in names)
            or len(set(names)) != size):
        raise ValueError("At least two distinct, nonempty player names are required")
    index = {name: i for i, name in enumerate(sorted(names))}
    table = {name: dict(games=0, wins=0, draws=0, losses=0, points=0.0) for name in index}
    pairs = {}
    for left, right, score in games:
        if left not in index or right not in index or left == right:
            raise ValueError(f"Expected two distinct registered players, got {left!r} and {right!r}")
        if type(score) not in (int, float) or score not in (0, 0.5, 1):
            raise ValueError(f"Invalid game score {score!r}")
        for name, result in ((left, score), (right, 1 - score)):
            row = table[name]
            row["games"] += 1
            row["points"] += result
            row[{0: "losses", 0.5: "draws", 1: "wins"}[result]] += 1
        i, j = index[left], index[right]
        if i > j:
            i, j, score = j, i, 1 - score
        pair = pairs.setdefault((i, j), [0, 0.0])
        pair[0] += 1
        pair[1] += score

    values, lower = _fit(size, sorted(pairs.items()))
    mean = sum(values) / size
    for name, i in index.items():
        table[name]["elo"] = 1500 + _SCALE * (values[i] - mean)
        contrast = [-1 / size] * size
        contrast[i] += 1
        column = _solve(lower, contrast)
        variance = sum(a * b for a, b in zip(contrast, column))
        table[name]["se"] = _SCALE * math.sqrt(variance)
    return table
