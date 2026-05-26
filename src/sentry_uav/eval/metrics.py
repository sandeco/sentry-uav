"""Pure-function evaluation metrics over numpy arrays (RF-08).

The metrics here mirror the definitions reported in the SENTRY paper. All
inputs are arrays so the same functions back the CLI eval command, the
notebooks for the SoftwareX illustrative example, and unit tests.
"""

from __future__ import annotations

import numpy as np

CHI2_95_DF2: float = 5.991


def iou(box_a: np.ndarray, box_b: np.ndarray) -> np.ndarray:
    """Vectorized IoU between two batches of top-left ``(x, y, w, h)`` boxes.

    Both arguments are ``(N, 4)``. Returns ``(N,)`` floats in ``[0, 1]``.
    """
    a = np.asarray(box_a, dtype=np.float64)
    b = np.asarray(box_b, dtype=np.float64)
    if a.shape != b.shape or a.ndim != 2 or a.shape[1] != 4:
        raise ValueError(
            f"boxes must have matching shape (N, 4); got {a.shape}, {b.shape}"
        )
    ax1, ay1 = a[:, 0], a[:, 1]
    ax2, ay2 = ax1 + a[:, 2], ay1 + a[:, 3]
    bx1, by1 = b[:, 0], b[:, 1]
    bx2, by2 = bx1 + b[:, 2], by1 + b[:, 3]

    inter_w = np.maximum(0.0, np.minimum(ax2, bx2) - np.maximum(ax1, bx1))
    inter_h = np.maximum(0.0, np.minimum(ay2, by2) - np.maximum(ay1, by1))
    inter = inter_w * inter_h
    area_a = a[:, 2] * a[:, 3]
    area_b = b[:, 2] * b[:, 3]
    union = area_a + area_b - inter
    out = np.zeros_like(union)
    mask = union > 0
    out[mask] = inter[mask] / union[mask]
    return out


def iou_hit_rate(
    pred_boxes: np.ndarray, gt_boxes: np.ndarray, threshold: float = 0.5
) -> float:
    """Fraction of pairs whose IoU is at or above ``threshold``."""
    if threshold < 0.0 or threshold > 1.0:
        raise ValueError("threshold must be in [0, 1]")
    ious = iou(pred_boxes, gt_boxes)
    if ious.size == 0:
        return 0.0
    return float((ious >= threshold).mean())


def mahalanobis_squared(
    points: np.ndarray, means: np.ndarray, sigmas_xy: np.ndarray, rhos: np.ndarray
) -> np.ndarray:
    """Squared Mahalanobis distance under a 2D Gaussian per sample.

    ``points``, ``means`` are ``(N, 2)``; ``sigmas_xy`` is ``(N, 2)``; ``rhos``
    is ``(N,)``. Returns ``(N,)``.
    """
    p = np.asarray(points, dtype=np.float64)
    mu = np.asarray(means, dtype=np.float64)
    s = np.asarray(sigmas_xy, dtype=np.float64)
    r = np.asarray(rhos, dtype=np.float64)
    if p.ndim != 2 or p.shape[1] != 2:
        raise ValueError(f"points must have shape (N, 2); got {p.shape}")
    if mu.shape != p.shape or s.shape != p.shape:
        raise ValueError("means and sigmas must match points shape")
    if r.shape != (p.shape[0],):
        raise ValueError(f"rhos must have shape (N,); got {r.shape}")
    dx = (p[:, 0] - mu[:, 0]) / s[:, 0]
    dy = (p[:, 1] - mu[:, 1]) / s[:, 1]
    one_minus_r2 = np.clip(1.0 - r * r, 1e-12, 1.0)
    d2 = (dx * dx - 2.0 * r * dx * dy + dy * dy) / one_minus_r2
    return d2


def mahalanobis_hit_rate(
    points: np.ndarray,
    means: np.ndarray,
    sigmas_xy: np.ndarray,
    rhos: np.ndarray,
    *,
    chi2: float = CHI2_95_DF2,
) -> float:
    """Fraction of points whose squared Mahalanobis distance falls under chi2."""
    d2 = mahalanobis_squared(points, means, sigmas_xy, rhos)
    return float((d2 <= chi2).mean()) if d2.size else 0.0


def picp(d2_values: np.ndarray, *, chi2: float = CHI2_95_DF2) -> float:
    """Prediction Interval Coverage Probability at the 95% level."""
    arr = np.asarray(d2_values, dtype=np.float64)
    if arr.size == 0:
        return 0.0
    return float((arr <= chi2).mean())


def ece(
    confidences: np.ndarray,
    correctness: np.ndarray,
    *,
    n_bins: int = 15,
) -> float:
    """Expected Calibration Error with equal-width bins on ``confidences``."""
    conf = np.asarray(confidences, dtype=np.float64)
    corr = np.asarray(correctness, dtype=np.float64)
    if conf.shape != corr.shape:
        raise ValueError("confidences and correctness must share shape")
    if conf.size == 0:
        return 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    err = 0.0
    n = conf.size
    for lo, hi in zip(bins[:-1], bins[1:], strict=False):
        if hi == 1.0:
            mask = (conf >= lo) & (conf <= hi)
        else:
            mask = (conf >= lo) & (conf < hi)
        if not mask.any():
            continue
        bin_conf = conf[mask].mean()
        bin_acc = corr[mask].mean()
        err += (mask.sum() / n) * abs(bin_conf - bin_acc)
    return float(err)


def sharpness(sigmas_xy: np.ndarray, *, chi2: float = CHI2_95_DF2) -> float:
    """Mean 95% ellipse area in the input units squared."""
    s = np.asarray(sigmas_xy, dtype=np.float64)
    if s.ndim != 2 or s.shape[1] != 2:
        raise ValueError(f"sigmas must have shape (N, 2); got {s.shape}")
    if s.size == 0:
        return 0.0
    return float((np.pi * chi2 * s[:, 0] * s[:, 1]).mean())


def nll(
    points: np.ndarray, means: np.ndarray, sigmas_xy: np.ndarray, rhos: np.ndarray
) -> float:
    """Mean negative log-likelihood under the 2D Gaussian per sample."""
    p = np.asarray(points, dtype=np.float64)
    mu = np.asarray(means, dtype=np.float64)
    s = np.asarray(sigmas_xy, dtype=np.float64)
    r = np.asarray(rhos, dtype=np.float64)
    d2 = mahalanobis_squared(p, mu, s, r)
    log_det = np.log(np.clip(s[:, 0] * s[:, 1], 1e-12, None)) + 0.5 * np.log(
        np.clip(1.0 - r * r, 1e-12, 1.0)
    )
    log2pi = np.log(2.0 * np.pi)
    out = log2pi + log_det + 0.5 * d2
    return float(out.mean())


__all__ = [
    "CHI2_95_DF2",
    "ece",
    "iou",
    "iou_hit_rate",
    "mahalanobis_hit_rate",
    "mahalanobis_squared",
    "nll",
    "picp",
    "sharpness",
]
