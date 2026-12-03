"""Leave-one-site-out (merkez dışı) validation helpers.

Design (pre-registered): docs/design/2026-11-02-merkez-disi-dogrulama-tasarim.md.
"""
import numpy as np
import pandas as pd

MARGIN_MM = 0.05


def interpret_loco(lo: float, hi: float, margin: float = MARGIN_MM) -> str:
    """Pre-registered wording (design section 4) for the CI of MAE(unseen-site model) - MAE(full model)."""
    if hi < margin:
        return "CNN, eğitimde hiç görmediği merkezlerde de neredeyse aynı doğrulukta ölçüyor (kayıp 0,05 mm'den az)."
    if lo > margin:
        return "CNN, eğitimde görmediği merkezlerde anlamlı ölçüde daha kötü ölçüyor (kayıp 0,05 mm'den fazla)."
    return "Bu veride CNN'in görmediği merkezlerdeki kaybının 0,05 mm'den az olduğu gösterilemedi."


def loco_did(df: pd.DataFrame, n_boot: int = 2000, seed: int = 2026) -> dict:
    """Difference in differences: mean(e_loco - e_full | unseen site) - mean(e_loco - e_full | seen site).
    df: one row per (knee, site model) with e_full, e_loco, unseen, group (patient); CI from resampling patients."""
    d = df.dropna(subset=["e_full", "e_loco"]).reset_index(drop=True)
    gap, unseen = (d.e_loco - d.e_full).to_numpy(), d.unseen.to_numpy(bool)

    def stat(idx):
        g, u = gap[idx], unseen[idx]
        return g[u].mean() - g[~u].mean()

    uniq, inv = np.unique(d.group.to_numpy(), return_inverse=True)
    members = [np.where(inv == i)[0] for i in range(len(uniq))]
    rng = np.random.default_rng(seed)
    boots = [stat(np.concatenate([members[i] for i in rng.integers(0, len(uniq), len(uniq))])) for _ in range(n_boot)]
    lo, hi = np.nanpercentile(boots, [2.5, 97.5])
    return {"diff": float(stat(np.arange(len(d)))), "lo": float(lo), "hi": float(hi)}
