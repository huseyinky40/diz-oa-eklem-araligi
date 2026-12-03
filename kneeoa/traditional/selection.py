"""Choosing the traditional arm's configuration (field of view x input size) on val.

A configuration is eligible only if it measures the medial compartment in at least `min_coverage` of
the val knees: a method that fails on most knees is not a usable measurement, and its MAE on the few
knees it does measure says little. Eligible configurations are compared by medial MAE against OAI
`mcmjsw` on the knees that all of them measured, so none wins by skipping hard knees.
"""
import pandas as pd

from kneeoa.metrics import mae


def select_config(val: pd.DataFrame, min_coverage: float = 0.5):
    """val: one row per (knee_id, fov_mm, out_px) with medial_min_mm (NaN = not measured) and mcmjsw.

    Returns ((fov_mm, out_px), summary DataFrame).
    """
    keys = ["fov_mm", "out_px"]
    cov = val.groupby(keys).medial_min_mm.apply(lambda s: s.notna().mean())
    eligible = cov[cov >= min_coverage].index
    if len(eligible) == 0:
        raise ValueError(f"no configuration measures >= {min_coverage:.0%} of val knees")
    wide = val.pivot(index="knee_id", columns=keys, values="medial_min_mm")
    common = wide[list(eligible)].dropna().index
    rows = []
    for (fov, px), g in val.groupby(keys):
        g = g.set_index("knee_id")
        own = g.medial_min_mm.notna()
        ok = (fov, px) in eligible
        c = g.loc[common]
        rows.append({"fov_mm": fov, "out_px": px, "coverage": own.mean(), "n_measured": int(own.sum()),
                     "mae_own": mae(g.mcmjsw[own], g.medial_min_mm[own]),
                     "bias_own": float((g.medial_min_mm[own] - g.mcmjsw[own]).mean()),
                     "eligible": ok, "n_common": len(common) if ok else 0,
                     "mae_common": mae(c.mcmjsw, c.medial_min_mm) if ok else float("nan")})
    summ = pd.DataFrame(rows)
    best = summ.loc[summ.mae_common.idxmin()]
    return (int(best.fov_mm), int(best.out_px)), summ
