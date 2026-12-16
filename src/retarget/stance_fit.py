"""Offline least-squares fit of world XY ankle corrections in metres."""
import numpy as np


def fit_residuals(mask, residual, *, weight=2.0, radius=2):
    """Fit one translation per support run plus independent neighbouring swing offsets.

    D is the second-difference operator. Minimize ||x||² + weight ||Dx||²
    for x = residual + Bc. B repeats a column inside each contiguous stance.
    The fit can shift an entire stance, never its internal target increments.
    """
    mask = np.asarray(mask, bool)
    n = len(mask)
    r = np.array(residual, dtype=float, copy=True)
    if mask.shape != (n,) or r.shape != (n, 2) or not np.isfinite(r).all():
        raise ValueError("Expected a mask and finite (T,2) offsets")
    if radius < 0 or not np.isfinite(weight) or weight < 0:
        raise ValueError("Invalid radius or weight")
    r[~mask] = 0
    if not mask.any():
        return r
    labels = np.full(n, -1)
    count = 0
    for t, support in enumerate(mask):
        if support:
            if t == 0 or not mask[t-1]:
                count += 1
            labels[t] = count - 1
        elif mask[max(0, t-radius):t+radius+1].any():
            count += 1
            labels[t] = count - 1
    basis = np.zeros((n, count))
    valid = np.nonzero(labels >= 0)[0]
    basis[valid, labels[valid]] = 1.
    d2 = np.diff(basis, n=2, axis=0)
    lhs = basis.T @ basis + weight * d2.T @ d2
    rhs = basis.T @ r + weight * d2.T @ np.diff(r, n=2, axis=0)
    return r - basis @ np.linalg.solve(lhs, rhs)


def fit_offsets(positions, mask, rolling, **options):
    """positions = uncorrected world ankle track plus root travel."""
    r = np.zeros_like(positions, dtype=float)
    for t, support in enumerate(mask):
        if support:
            if t == 0 or not mask[t-1]:
                origin = positions[t]
            r[t] = origin + rolling[t] - positions[t]
    fitted = fit_residuals(mask, r, **options)
    return np.where(np.asarray(mask)[:, None], rolling + (fitted - r), fitted)
