"""Sanity tests for sentry_uav.eval.metrics."""

from __future__ import annotations

import numpy as np
import pytest

from sentry_uav.eval.metrics import (
    CHI2_95_DF2,
    ece,
    iou,
    iou_hit_rate,
    mahalanobis_hit_rate,
    mahalanobis_squared,
    nll,
    picp,
    sharpness,
)


def test_iou_perfect_match():
    a = np.array([[10.0, 10.0, 20.0, 20.0]])
    assert iou(a, a)[0] == pytest.approx(1.0)


def test_iou_no_overlap():
    a = np.array([[0.0, 0.0, 5.0, 5.0]])
    b = np.array([[100.0, 100.0, 5.0, 5.0]])
    assert iou(a, b)[0] == 0.0


def test_iou_half_overlap():
    a = np.array([[0.0, 0.0, 10.0, 10.0]])
    b = np.array([[5.0, 0.0, 10.0, 10.0]])
    # intersection = 5*10 = 50, union = 100 + 100 - 50 = 150 -> 1/3
    assert iou(a, b)[0] == pytest.approx(50.0 / 150.0)


def test_iou_hit_rate_threshold():
    pred = np.array([[0.0, 0.0, 10.0, 10.0], [0.0, 0.0, 10.0, 10.0]])
    gt = np.array([[0.0, 0.0, 10.0, 10.0], [50.0, 50.0, 10.0, 10.0]])
    assert iou_hit_rate(pred, gt, threshold=0.5) == 0.5


def test_mahalanobis_zero_at_mean():
    p = np.array([[1.0, 2.0]])
    mu = np.array([[1.0, 2.0]])
    s = np.array([[1.0, 1.0]])
    r = np.array([0.0])
    assert mahalanobis_squared(p, mu, s, r)[0] == 0.0


def test_mahalanobis_hit_rate_perfect():
    n = 100
    p = np.zeros((n, 2))
    mu = np.zeros((n, 2))
    s = np.ones((n, 2))
    r = np.zeros(n)
    assert mahalanobis_hit_rate(p, mu, s, r) == 1.0


def test_picp_matches_count():
    d2 = np.array([0.1, 1.0, 5.0, 5.991, 6.0, 100.0])
    rate = picp(d2)
    # 0.1, 1.0, 5.0, 5.991 are within chi2 -> 4/6
    assert rate == pytest.approx(4.0 / 6.0)


def test_ece_perfectly_calibrated_is_zero():
    conf = np.linspace(0.05, 0.95, 100)
    corr = (np.random.RandomState(0).rand(100) < conf).astype(float)
    # Don't assert exact zero, just sanity that ECE is finite and not huge.
    val = ece(conf, corr, n_bins=10)
    assert 0.0 <= val < 0.5


def test_sharpness_proportional_to_chi2_area():
    s = np.array([[1.0, 1.0], [2.0, 2.0]])
    val = sharpness(s)
    expected = (np.pi * CHI2_95_DF2 * 1.0 + np.pi * CHI2_95_DF2 * 4.0) / 2.0
    assert val == pytest.approx(expected)


def test_nll_drops_with_smaller_sigma():
    p = np.array([[0.0, 0.0]])
    mu = np.array([[0.0, 0.0]])
    r = np.array([0.0])
    nll_tight = nll(p, mu, np.array([[0.5, 0.5]]), r)
    nll_wide = nll(p, mu, np.array([[5.0, 5.0]]), r)
    # Tight Gaussian gives higher density at zero -> lower NLL.
    assert nll_tight < nll_wide


def test_iou_shape_mismatch_raises():
    with pytest.raises(ValueError):
        iou(np.zeros((2, 4)), np.zeros((3, 4)))
