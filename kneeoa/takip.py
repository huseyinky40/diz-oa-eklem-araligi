"""Follow-up (takip) experiment: how well a method measures the 4-year change in medial minimum JSW.

Changes are compared on the OAI raw scale: a crop-scale measurement is converted with its own visit's
impixsz / DICOM pixel spacing (design docs/design/2026-11-01-takip-deneyi-tasarim.md, section 5).
All functions leave out pairs with a missing value.
"""
import numpy as np
import pandas as pd

from kneeoa.metrics import auc, bland_altman, lins_ccc, mae, paired_bootstrap, pearson_r

EVENT_MM = -0.7


def to_raw(crop_mm, impixsz, spacing) -> np.ndarray:
    """Crop-scale mm -> OAI raw mm for one visit."""
    return np.asarray(crop_mm, float) * np.asarray(impixsz, float) / np.asarray(spacing, float)


def model_sources(preds_v00: pd.DataFrame, knee_ids) -> pd.Series:
    """The model that measured each knee at V00 ('full' or 'foldK'); V06 must use the same one."""
    p = preds_v00[preds_v00.knee_id.isin(set(knee_ids))]
    if p.knee_id.duplicated().any():
        raise ValueError("a knee has more than one V00 prediction")
    src = p.set_index("knee_id").source.reindex(list(knee_ids))
    if src.isna().any():
        raise ValueError(f"{int(src.isna().sum())} knees have no V00 prediction")
    return src.astype(str)


def _complete(*cols):
    a = [np.asarray(c, float) for c in cols]
    ok = np.logical_and.reduce([~np.isnan(c) for c in a])
    return [c[ok] for c in a]


def change_agreement(d_ref, d_method) -> dict:
    y, p = _complete(d_ref, d_method)
    return {"n": int(y.size), "mae": mae(y, p), **bland_altman(y, p), "ccc": lins_ccc(y, p), "r": pearson_r(y, p)}


def srm(d) -> float:
    (d,) = _complete(d)
    return float(d.mean() / d.std(ddof=1))


def detection(event, d_method, threshold: float = EVENT_MM) -> dict:
    """Expert-defined progression vs the method's change: AUC of -change, and the method's own threshold."""
    e, d = _complete(np.asarray(event, float), d_method)
    e = e.astype(bool)
    hit = d <= threshold
    return {"n": int(e.size), "auc": auc(e, -d), "sens": float(hit[e].mean()), "spec": float((~hit[~e]).mean())}


def head_to_head(df: pd.DataFrame, ref: str, a: str, b: str, groups: str) -> dict:
    """MAE(a) - MAE(b) against ref on rows where all three are present; patient-level paired bootstrap."""
    d = df.dropna(subset=[ref, a, b, groups])
    return {"n": len(d), "n_groups": int(d[groups].nunique()),
            **paired_bootstrap(d[ref].to_numpy(float), d[a].to_numpy(float), d[b].to_numpy(float),
                               d[groups].to_numpy(), mae)}


def interpret_primary(lo: float, hi: float) -> str:
    """Pre-registered wording (design section 9) for the CI of MAE_change(CNN) - MAE_change(traditional)."""
    if hi < 0:
        return "CNN, eklem boşluğu değişimini geleneksel yöntemden daha doğru ölçüyor."
    if lo > 0:
        return ("Bu veride CNN'in değişim ölçümündeki üstünlüğü gösterilemedi; geleneksel yöntem değişimi anlamlı "
                "ölçüde daha doğru ölçüyor.")
    return "Bu veride CNN'in değişim ölçümündeki üstünlüğü gösterilemedi."
