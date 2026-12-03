"""The reference paper's grading layer (Helaly et al., MBEC 2025): JSN percentage (Eq. 2), JSN classes, intercondylar
osteophytes (Algorithm 6) and the KL rule table (Table 4).

Design: docs/design/2026-11-02-ek-analizler-tasarim.md, section C. Where the paper leaves details open:
  - JSN classes: 0 = 0%, 1 = (0, 25), 2 = [25, 50], 3 = (50, 75], 4 = above 75 ("51%-75%" read as above 50);
  - Algorithm 6 runs on the tibia edge of our trace in regions r4-r5; a peak is a strict local maximum of the
    surface (minimum row); each side is walked away from the peak while the slope to the peak stays >= slope_min,
    and that side's height is the drop at the last such point. The fused-edge rule (line 20) is not applied: our
    trace leaves fused columns out, so it cannot see them;
  - Table 4 does not cover every case: the grade is the highest grade not above the JSN band whose osteophyte
    requirement is met (grade 1 needs none), and 100% JSN is grade 4.
"""
import numpy as np
import pandas as pd

KL_MIN_OSTEOPHYTES = {1: 0, 2: 1, 3: 2, 4: 2}


def jsn_percent(jsw, jsw_min: float, jsw_avg: float) -> np.ndarray:
    """Eq. 2: 100 * (JSW_min - JSW) / JSW_avg when JSW < JSW_min, else 0; clipped to [0, 100]."""
    j = np.asarray(jsw, float)
    p = np.where(j < jsw_min, 100 * (jsw_min - j) / jsw_avg, 0.0)
    return np.where(np.isnan(j), np.nan, np.clip(p, 0, 100))


def jsn_class(pct) -> np.ndarray:
    p = np.asarray(pct, float)
    c = np.select([p == 0, p < 25, p <= 50, p <= 75], [0, 1, 2, 3], 4).astype(float)
    return np.where(np.isnan(p), np.nan, c)


def kl_from_rules(pct, n_osteophytes) -> np.ndarray:
    p, o = np.asarray(pct, float), np.asarray(n_osteophytes, float)
    out = np.full(p.shape, np.nan)
    for i, (pi, oi) in enumerate(zip(p, o)):
        if np.isnan(pi):
            continue
        band = 1 if pi < 25 else 2 if pi <= 50 else 3 if pi <= 75 else 4
        g = max(k for k in range(1, band + 1) if oi >= KL_MIN_OSTEOPHYTES[k])
        out[i] = 4 if pi >= 100 else g
    return out


def intercondylar_osteophytes(trace: pd.DataFrame, regions, gap_px: float, slope_min: float = 1.0) -> int:
    """Number of osteophytic peaks on the tibia edge in regions r4-r5 (Algorithm 6); height_min = gap / 3."""
    t = trace[(trace.col >= regions[3][0]) & (trace.col < regions[4][1])].sort_values("col")
    x, y = t.col.to_numpy(float), t.tibia_y.to_numpy(float)

    def side_height(p, step):
        h, j = 0.0, p + step
        while 0 <= j < len(y) and (y[j] - y[p]) / abs(x[j] - x[p]) >= slope_min:
            h, j = y[j] - y[p], j + step
        return h

    return sum(1 for p in range(1, len(y) - 1)
               if y[p] < y[p - 1] and y[p] < y[p + 1] and min(side_height(p, -1), side_height(p, 1)) > gap_px / 3)


def interpret_kl(lo: float, hi: float) -> str:
    """Pre-registered wording (design C) for the CI of accuracy(CNN KL) - accuracy(paper KL)."""
    base = "Bu veride CNN tabanlı KL derecelemesinin daha doğru olduğu gösterilemedi"
    if lo > 0:
        return "CNN tabanlı KL derecelemesi, makalenin kural tabanlı derecelemesinden daha doğru."
    if hi < 0:
        return base + "; makalenin derecelemesi anlamlı ölçüde daha doğru."
    return base + "."
