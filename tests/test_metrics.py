import numpy as np
import pytest

from kneeoa.metrics import auc, bland_altman, brier, lins_ccc, mae, paired_bootstrap, pearson_r, rmse


def test_mae_rmse():
    assert mae([1, 2, 3], [1, 2, 5]) == pytest.approx(2 / 3)
    assert rmse([0, 0], [3, 4]) == pytest.approx(np.sqrt(12.5))


def test_pearson_perfect():
    assert pearson_r([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)


def test_ccc_perfect_and_shifted():
    y = np.array([1.0, 2, 3, 4])
    assert lins_ccc(y, y) == pytest.approx(1.0)
    assert lins_ccc(y, y + 1) < 1.0


def test_bland_altman_bias():
    r = bland_altman([1, 2, 3], [2, 3, 4])
    assert r["bias"] == pytest.approx(1.0) and r["loa_low"] == pytest.approx(1.0)


def test_paired_bootstrap_resamples_groups_and_is_deterministic():
    y = np.arange(20.0)
    a = y + 0.1
    b = y + 1.0
    g = np.repeat(np.arange(10), 2)
    r1 = paired_bootstrap(y, a, b, g, mae, n_boot=200)
    r2 = paired_bootstrap(y, a, b, g, mae, n_boot=200)
    assert r1 == r2 and r1["diff"] == pytest.approx(-0.9) and r1["hi"] < 0


def test_metrics_ignore_nan_pairs():
    assert mae([1, np.nan, 3], [1, 5, 3]) == 0.0


def test_auc_and_brier():
    assert auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == pytest.approx(1.0)
    assert brier([0, 1], [0.0, 1.0]) == pytest.approx(0.0)
