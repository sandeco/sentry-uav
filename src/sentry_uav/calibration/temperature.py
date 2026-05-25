"""Temperature Scaling calibration for PROBE.

Pure functions extracted from the research script. The library exposes only
the math: a temperature solver that finds tau such that PICP@95 equals the
target, and a helper that computes PICP from a vector of squared Mahalanobis
distances. The default tau of 1.28 is the calibrated value reported in the
SENTRY paper for the published PROBE checkpoint.
"""

from __future__ import annotations

import numpy as np

DEFAULT_TAU: float = 1.28
CHI2_95_DF2: float = 5.991  # chi-squared 95th percentile, 2 degrees of freedom


def find_temperature(
    d2_values: np.ndarray,
    target_picp: float = 0.95,
    chi2_val: float = CHI2_95_DF2,
) -> float:
    """Solve for tau such that PICP(tau) equals target_picp.

    PICP(tau) = count(d2 <= chi2_val * tau**2) / N. Sorting the squared
    Mahalanobis distances and indexing at the quantile gives a closed-form
    solution.
    """
    d2_sorted = np.sort(np.asarray(d2_values, dtype=np.float64))
    n = len(d2_sorted)
    if n == 0:
        raise ValueError("d2_values must be non-empty")
    target_idx = int(target_picp * n)
    if target_idx >= n:
        target_idx = n - 1
    tau2 = d2_sorted[target_idx] / chi2_val
    return float(np.sqrt(tau2))


def picp_from_mahalanobis(
    d2_values: np.ndarray,
    tau: float = DEFAULT_TAU,
    chi2_val: float = CHI2_95_DF2,
) -> float:
    """Compute PICP@95 given squared Mahalanobis distances and a tau."""
    d2 = np.asarray(d2_values, dtype=np.float64)
    return float((d2 <= chi2_val * tau * tau).mean())
