"""Pain link (ağrı): is a method's 4-year JSW narrowing associated with worsening knee pain (WOMAC)?

Design (pre-registered): docs/design/2026-11-02-ek-analizler-tasarim.md, section B. The association of a method
is r = -Spearman(JSW change, pain change): positive when more narrowing goes with more pain.
"""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr


def knee_pain(womac: pd.DataFrame, visit: str, name: str) -> pd.DataFrame:
    """Per-knee WOMAC pain of one visit: side 1 = right, side 2 = left (OAI coding)."""
    w = womac[womac.visit == visit].drop_duplicates("src_subject_id")
    out = [w[["src_subject_id"]].assign(side=s, **{name: pd.to_numeric(w[c], errors="coerce").to_numpy()})
           for s, c in ((1, "womac_pain_right"), (2, "womac_pain_left"))]
    return pd.concat(out, ignore_index=True)


def assoc(d_jsw, d_pain) -> float:
    x, y = np.asarray(d_jsw, float), np.asarray(d_pain, float)
    ok = ~(np.isnan(x) | np.isnan(y))
    return float(-spearmanr(x[ok], y[ok]).statistic)


def assoc_diff(df: pd.DataFrame, a: str, b: str, pain: str, groups: str, n_boot: int = 2000, seed: int = 2026) -> dict:
    """r_a - r_b on rows where a, b and pain are all present; 95% CI from resampling whole patients."""
    d = df.dropna(subset=[a, b, pain, groups]).reset_index(drop=True)
    ra, rb = assoc(d[a], d[pain]), assoc(d[b], d[pain])
    uniq, inv = np.unique(d[groups].to_numpy(), return_inverse=True)
    members = [np.where(inv == i)[0] for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        s = d.iloc[np.concatenate([members[i] for i in rng.integers(0, len(uniq), len(uniq))])]
        boots.append(assoc(s[a], s[pain]) - assoc(s[b], s[pain]))
    lo, hi = np.nanpercentile(boots, [2.5, 97.5])
    return {"n": len(d), "n_groups": len(uniq), "r_a": ra, "r_b": rb, "diff": ra - rb, "lo": float(lo), "hi": float(hi)}


def within_person(df: pd.DataFrame, col: str, pain: str) -> dict:
    """Right-minus-left differences of patients with both knees: association of the JSW-change difference with
    the pain-change difference (person-level factors cancel)."""
    w = df.dropna(subset=[col, pain]).pivot_table(index="src_subject_id", columns="side", values=[col, pain])
    w = w.dropna()
    return {"n_patients": len(w), "r": assoc(w[(col, 1)] - w[(col, 2)], w[(pain, 1)] - w[(pain, 2)])}


def interpret_pain(lo: float, hi: float) -> str:
    """Pre-registered wording (design B) for the CI of r_CNN - r_traditional."""
    base = "Bu veride CNN'in ölçtüğü daralmanın ağrıyla daha güçlü ilişkili olduğu gösterilemedi"
    if lo > 0:
        return "CNN'in ölçtüğü daralma, ağrıdaki kötüleşmeyle geleneksel yöntemin ölçtüğünden daha güçlü ilişkili."
    if hi < 0:
        return base + "; geleneksel yöntemin ölçtüğü daralma anlamlı ölçüde daha güçlü ilişkili."
    return base + "."
