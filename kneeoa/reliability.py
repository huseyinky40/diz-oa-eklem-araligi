"""Uncertainty (güvensizlik) score: how much the 6 Part 1 models (full, fold0..4) disagree on a knee.

Design (pre-registered): docs/design/2026-11-01-guvenilirlik-skoru-tasarim.md. Only knees none of the models learned
from (val, test) may be scored; the flag threshold comes from val alone.
"""
import numpy as np
import pandas as pd


def spread(preds) -> np.ndarray:
    """Per-knee standard deviation (ddof = 1) across the models' predictions; NaN if any model is missing."""
    p = np.asarray(preds, float)
    return np.where(np.isnan(p).any(axis=1), np.nan, np.nanstd(p, axis=1, ddof=1))


def flag_threshold(u_val, q: float = 0.95) -> float:
    return float(np.nanquantile(np.asarray(u_val, float), q))


def flagged_mae_diff(e, flagged, groups, n_boot: int = 2000, seed: int = 2026) -> dict:
    """mean(e | flagged) - mean(e | not flagged), 95% CI from resampling whole patients."""
    e, flagged, groups = np.asarray(e, float), np.asarray(flagged, bool), np.asarray(groups)
    ok = ~np.isnan(e)
    e, flagged, groups = e[ok], flagged[ok], groups[ok]
    diff = e[flagged].mean() - e[~flagged].mean()
    uniq, inv = np.unique(groups, return_inverse=True)
    members = [np.where(inv == i)[0] for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        idx = np.concatenate([members[i] for i in rng.integers(0, len(uniq), len(uniq))])
        f = flagged[idx]
        if f.any() and (~f).any():
            boots.append(e[idx][f].mean() - e[idx][~f].mean())
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"diff": float(diff), "lo": float(lo), "hi": float(hi),
            "n_flagged": int(flagged.sum()), "n_unflagged": int((~flagged).sum())}


def risk_coverage(u, e, fractions) -> pd.DataFrame:
    """MAE of the knees kept when the given fraction with the highest u is referred to an expert."""
    u, e = np.asarray(u, float), np.asarray(e, float)
    ok = ~(np.isnan(u) | np.isnan(e))
    u, e = u[ok], e[ok]
    order = np.argsort(-u, kind="stable")
    rows = []
    for f in fractions:
        k = int(round(f * len(u)))
        kept = e[order[k:]]
        rows.append({"fraction_referred": f, "n_kept": len(kept), "mae_kept": float(kept.mean())})
    return pd.DataFrame(rows)


def capture(u, e, fractions, cut: float) -> pd.DataFrame:
    """How many knees with e > cut are among the given fraction with the highest u, and how many a random pick finds."""
    u, e = np.asarray(u, float), np.asarray(e, float)
    ok = ~(np.isnan(u) | np.isnan(e))
    u, e = u[ok], e[ok]
    big = e[np.argsort(-u, kind="stable")] > cut
    rows = []
    for f in fractions:
        k = int(round(f * len(u)))
        rows.append({"fraction_referred": f, "n_referred": k, "n_big": int(big.sum()), "caught": int(big[:k].sum()),
                     "by_chance": float(big.sum() * k / len(u))})
    return pd.DataFrame(rows)


def interpret_reliability(lo: float, hi: float) -> str:
    """Pre-registered wording (design section 4) for the CI of MAE(flagged) - MAE(not flagged)."""
    if lo > 0:
        return "Güvensizlik skoru, CNN'in hatalı ölçümlerini ayırt ediyor."
    if hi < 0:
        return ("Bu veride güvensizlik skorunun hatalı ölçümleri ayırt ettiği gösterilemedi; işaretli dizlerin hatası "
                "anlamlı ölçüde daha küçük.")
    return "Bu veride güvensizlik skorunun hatalı ölçümleri ayırt ettiği gösterilemedi."


def interpret_change_reliability(lo: float, hi: float) -> str:
    """Pre-registered wording (docs/design/2026-11-02-ek-analizler-tasarim.md, A) for the CI of
    MAE_change(flagged) - MAE_change(not flagged)."""
    base = "Bu veride değişim güvensizlik skorunun hatalı değişim ölçümlerini ayırt ettiği gösterilemedi"
    if lo > 0:
        return "Değişim güvensizlik skoru, CNN'in hatalı değişim ölçümlerini ayırt ediyor."
    if hi < 0:
        return base + "; işaretli dizlerin değişim hatası anlamlı ölçüde daha küçük."
    return base + "."
