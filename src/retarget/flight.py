"""An optional source-height envelope. No detection labels or motion edits are inferred."""
import numpy as np


def envelope(source_z, stance, low=.005, high=.020, support_override=None):
    """Carry reliable source clearance. Ignore isolated peaks, suppress support conflicts.

    Inputs in metres, one source value per target frame at identical sample times.
    Override values are -1 unknown, 0 explicit air, 1 explicit support.
    """
    z = np.asarray(source_z, float)
    flags = np.asarray(stance, bool)
    if z.ndim != 1 or not len(z) or flags.shape != z.shape or not np.isfinite(z).all():
        raise ValueError("supply a finite, frame-aligned height sequence")
    if not 0 <= low < high:
        raise ValueError("expected 0 <= low < high")
    u = np.clip((z - low) / (high - low), 0., 1.)
    elevated = z > low
    sustained = elevated & (np.r_[False, elevated[:-1]] | np.r_[elevated[1:], False])
    weight = np.where(sustained & ~flags, u*u*(3-2*u), 0.)
    if support_override is not None:
        labels = np.asarray(support_override)
        if labels.shape != z.shape or not np.isin(labels, [-1, 0, 1]).all():
            raise ValueError("expected -1, 0 or 1 per frame")
        weight = np.where(labels < 0, weight, 1.-labels)
    return np.maximum(z, 0.) * weight


def select_path(candidates, smoothing=0.12):
    """Viterbi path over admissible per-frame arm rotations, cost + angular slew."""
    if not candidates or any(not row for row in candidates) or smoothing < 0:
        raise ValueError("require candidates at every frame and a nonnegative penalty")
    cost = np.array([v["cost"] for v in candidates[0]], float)
    links = []
    for before, now in zip(candidates, candidates[1:]):
        a = np.array([v["angles"] for v in before])
        b = np.array([v["angles"] for v in now])
        joint = cost[:, None] + smoothing*((a[:, None]-b[None, :])**2).sum(axis=2)
        links.append(joint.argmin(axis=0))
        cost = joint.min(axis=0) + [v["cost"] for v in now]
    ids = [int(cost.argmin())]
    for back in reversed(links):
        ids.append(int(back[ids[-1]]))
    return [row[i] for row, i in zip(candidates, reversed(ids), strict=True)]
