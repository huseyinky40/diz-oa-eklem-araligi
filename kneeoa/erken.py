"""Early-progression (erken ilerleme) experiment: does the CNN's 0-12 month change predict 12-48 month progression?

Design (pre-registered): docs/design/2026-11-01-erken-ilerleme-tasarim.md. Changes are on the OAI raw scale, each
visit converted with its own impixsz / DICOM pixel spacing. A knee whose outcome is missing is neither an event nor
a non-event.
"""
import pandas as pd

from kneeoa.takip import EVENT_MM, to_raw


def expert_reading(jsw_raw: pd.DataFrame, visit: str, name: str) -> pd.DataFrame:
    """Project-16 medial minimum JSW of one visit, one row per (patient, side); unmeasurable readings dropped."""
    r = jsw_raw[(jsw_raw.visit == visit) & (jsw_raw.readprj.astype(str) == "16")
                & (jsw_raw.nommjsw.fillna(0) != 1) & jsw_raw.mcmjsw.notna()]
    r = r.drop_duplicates(["src_subject_id", "side"])
    return r[["src_subject_id", "side", "mcmjsw"]].rename(columns={"mcmjsw": name}).reset_index(drop=True)


def add_outcomes(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    for start in ("12", "24"):
        delta = (d.mjsw48 - d[f"mjsw{start}"]).round(3)          # OAI readings have 3 decimals
        d[f"d{start}_48"] = delta
        d[f"event_{start}_48"] = (delta <= EVENT_MM).astype("boolean").mask(delta.isna())
    return d


def add_changes(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["d12_cnn"] = to_raw(d.cnn1_mcmjsw, d.impixsz1, d.spacing1) - to_raw(d.cnn0_mcmjsw, d.impixsz0, d.spacing0)
    d["d12_trad"] = (to_raw(d.trad1_med_alg3, d.impixsz1, d.spacing1)
                     - to_raw(d.trad0_med_alg3, d.impixsz0, d.spacing0))
    d["d12_expert"] = d.mjsw12 - d.mjsw0
    return d


def prediction_set(df: pd.DataFrame) -> pd.DataFrame:
    """Knees every prediction model is fit and compared on: 12-month expert reading and CNN change present."""
    return df[df.mjsw12.notna() & df.d12_cnn.notna()]


def interpret_early(lo: float, hi: float) -> str:
    """Pre-registered wording (design section 11) for the CI of AUC(B + ΔC) - AUC(B)."""
    if lo > 0:
        return ("CNN'in ilk yıl ölçtüğü değişim, sonraki 3 yıldaki ilerlemenin tahminine, başlangıçta bilinenlerin "
                "ötesinde katkı sağlıyor.")
    if hi < 0:
        return "Bu veride CNN'in ilk yıl değişim ölçümünün ek katkısı gösterilemedi; B + ΔC, B'den anlamlı ölçüde kötü."
    return "Bu veride CNN'in ilk yıl değişim ölçümünün ek katkısı gösterilemedi."
