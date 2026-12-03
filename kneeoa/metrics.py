"""Agreement and discrimination metrics. Every function drops pairs that contain NaN."""
import numpy as np
from sklearn.metrics import roc_auc_score


def _pairs(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    ok = ~(np.isnan(y) | np.isnan(p))
    return y[ok], p[ok]


def mae(y, p) -> float:
    y, p = _pairs(y, p)
    return float(np.mean(np.abs(p - y)))


def rmse(y, p) -> float:
    y, p = _pairs(y, p)
    return float(np.sqrt(np.mean((p - y) ** 2)))


def pearson_r(y, p) -> float:
    y, p = _pairs(y, p)
    return float(np.corrcoef(y, p)[0, 1])


def lins_ccc(y, p) -> float:
    """Lin's concordance correlation coefficient: 2 cov / (var_y + var_p + (mean_y - mean_p)^2)."""
    y, p = _pairs(y, p)
    cov = np.mean((y - y.mean()) * (p - p.mean()))
    return float(2 * cov / (y.var() + p.var() + (y.mean() - p.mean()) ** 2))


def bland_altman(y, p) -> dict:
    """Bias (mean of p - y) and 95% limits of agreement."""
    y, p = _pairs(y, p)
    d = p - y
    bias, sd = float(d.mean()), float(d.std(ddof=1)) if d.size > 1 else 0.0
    return {"bias": bias, "loa_low": bias - 1.96 * sd, "loa_high": bias + 1.96 * sd}


def auc(y_bin, score) -> float:
    y, s = _pairs(y_bin, score)
    return float(roc_auc_score(y.astype(int), s))


def brier(y_bin, prob) -> float:
    y, p = _pairs(y_bin, prob)
    return float(np.mean((p - y) ** 2))


def paired_bootstrap(y, p_a, p_b, groups, stat, n_boot=2000, seed=2026) -> dict:
    """diff = stat(y, p_a) - stat(y, p_b) with a 95% CI from resampling whole groups (patients)."""
    y, p_a, p_b, groups = (np.asarray(v) for v in (y, p_a, p_b, groups))
    ok = ~(np.isnan(y.astype(float)) | np.isnan(p_a.astype(float)) | np.isnan(p_b.astype(float)))
    y, p_a, p_b, groups = y[ok], p_a[ok], p_b[ok], groups[ok]
    diff = stat(y, p_a) - stat(y, p_b)
    uniq, inv = np.unique(groups, return_inverse=True)
    members = [np.where(inv == i)[0] for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot)
    for b in range(n_boot):
        idx = np.concatenate([members[i] for i in rng.integers(0, len(uniq), len(uniq))])
        boots[b] = stat(y[idx], p_a[idx]) - stat(y[idx], p_b[idx])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"diff": float(diff), "lo": float(lo), "hi": float(hi)}
