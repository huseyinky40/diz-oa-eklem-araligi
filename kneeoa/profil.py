"""Where along the joint does the 4-year narrowing happen? CNN vs expert JSW-profile change (profil experiment).

Design (pre-registered): docs/design/2026-11-01-profil-daralma-tasarim.md. Changes are on the OAI raw scale, each
visit converted with its own impixsz / DICOM pixel spacing. A knee enters a compartment's analysis only with a
complete profile (every location, both visits, expert and CNN).
"""
import numpy as np
import pandas as pd

from kneeoa.takip import to_raw


def expert_profile(jsw_raw: pd.DataFrame, visit: str, cols, prefix: str) -> pd.DataFrame:
    """Project-16 profile readings of one visit, one row per (patient, side), columns renamed prefix + col."""
    r = jsw_raw[(jsw_raw.visit == visit) & (jsw_raw.readprj.astype(str) == "16")]
    r = r.drop_duplicates(["src_subject_id", "side"])
    return r[["src_subject_id", "side"] + list(cols)].rename(columns={c: prefix + c for c in cols}).reset_index(drop=True)


def profile_changes(df: pd.DataFrame, cols) -> tuple:
    """(expert change, CNN change) per location: e6_ - e0_ and raw-scale cnn6_ - cnn0_."""
    d_exp = pd.DataFrame({c: df[f"e6_{c}"] - df[f"e0_{c}"] for c in cols}, index=df.index)
    d_cnn = pd.DataFrame({c: to_raw(df[f"cnn6_{c}"], df.impixsz6, df.spacing6)
                          - to_raw(df[f"cnn0_{c}"], df.impixsz0, df.spacing0) for c in cols}, index=df.index)
    return d_exp, d_cnn


def long_form(d_exp: pd.DataFrame, d_cnn: pd.DataFrame, groups: pd.Series) -> pd.DataFrame:
    """One row per (complete knee, location): expert change, CNN change, the knee's mean CNN change, patient."""
    ok = d_exp.notna().all(axis=1) & d_cnn.notna().all(axis=1)
    e, c, k = d_exp[ok], d_cnn[ok], d_exp.shape[1]
    return pd.DataFrame({"knee": np.repeat(e.index.values, k), "loc": np.tile(list(d_exp.columns), len(e)),
                         "ref": e.to_numpy().ravel(), "profile": c.to_numpy().ravel(),
                         "uniform": np.repeat(c.mean(axis=1).to_numpy(), k),
                         "group": np.repeat(groups[ok].to_numpy(), k)})


def argmin_agreement(d_exp: pd.DataFrame, d_cnn: pd.DataFrame, tol: int = 0) -> dict:
    """Share of complete knees whose most-narrowed location agrees within tol positions, and the rate expected
    if the two locations were independent (from each side's own location frequencies)."""
    ok = d_exp.notna().all(axis=1) & d_cnn.notna().all(axis=1)
    ie, ic = d_exp[ok].to_numpy().argmin(axis=1), d_cnn[ok].to_numpy().argmin(axis=1)
    k = d_exp.shape[1]
    pe, pc = np.bincount(ie, minlength=k) / len(ie), np.bincount(ic, minlength=k) / len(ic)
    chance = sum(pe[i] * pc[max(0, i - tol):i + tol + 1].sum() for i in range(k))
    return {"n": int(len(ie)), "rate": float((np.abs(ie - ic) <= tol).mean()), "chance": float(chance)}


def interpret_profile(lo: float, hi: float) -> str:
    """Pre-registered wording (design section 5) for the CI of MAE(profile) - MAE(single mean)."""
    if hi < 0:
        return ("CNN, daralmanın medial eklem boyunca nerede olduğunu ölçebiliyor: konuma özgü değişimleri, tek bir "
                "ortalama değişimden daha doğru.")
    if lo > 0:
        return ("Bu veride CNN'in daralmanın yerini ölçtüğü gösterilemedi; konuma özgü değişimleri tek bir "
                "ortalamadan anlamlı ölçüde kötü.")
    return "Bu veride CNN'in daralmanın yerini ölçtüğü gösterilemedi."
