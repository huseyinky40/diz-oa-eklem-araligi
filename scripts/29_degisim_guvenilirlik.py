"""Change uncertainty score (pre-registered: docs/design/2026-11-02-ek-analizler-tasarim.md, section A).

Written before any change-uncertainty result was computed. Uses the six Part 1 models' V00 and V06 measurements
of the val/test follow-up knees (data/processed/reliability_preds.csv); nothing is retrained or tuned.
  u_Δ = SD of the six models' raw-scale 4-year changes; e_Δ = |full-model change - expert change|
  tau = 95th percentile of u_Δ on val
  primary   : test, MAE_Δ(u_Δ > tau) - MAE_Δ(u_Δ <= tau), patient-level bootstrap -> interpret_change_reliability
  secondary : Spearman(u_Δ, e_Δ), AUC for e_Δ > 0.5 mm, risk-coverage, capture, Spearman(u_Δ, max single-visit u)

Output: reports/degisim_guvenilirlik.md
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.metrics import auc  # noqa: E402
from kneeoa.reliability import (capture, flag_threshold, flagged_mae_diff, interpret_change_reliability,  # noqa: E402
                                risk_coverage, spread)
from kneeoa.takip import to_raw  # noqa: E402

MODELS = ["m_full"] + [f"m_fold{k}" for k in range(5)]
FRACTIONS = [0.0, 0.01, 0.02, 0.05, 0.10, 0.20]
BIG_MM, HUGE_MM = 0.5, 1.0


def main():
    r = pd.read_csv(os.path.join(ROOT, "data/processed/reliability_preds.csv"))
    v0 = r[r.visit == "V00"].set_index("knee_id")
    v6 = r[r.visit == "V06"].set_index("knee_id")
    t = pd.read_csv(os.path.join(ROOT, "data/processed/takip_measurements.csv")).set_index("knee_id")
    k = v6.index.intersection(v0.index).intersection(t.index)
    t = t.loc[k]
    d = pd.DataFrame({m: to_raw(v6.loc[k, m], t.impixsz6, t.spacing6) - to_raw(v0.loc[k, m], t.impixsz0, t.spacing0)
                      for m in MODELS}, index=k)
    d["u"] = spread(d[MODELS].to_numpy())
    d["u0"], d["u6"] = spread(v0.loc[k, MODELS].to_numpy()), spread(v6.loc[k, MODELS].to_numpy())
    d["e"] = (d.m_full - t.delta_mm).abs()
    d[["split", "src_subject_id"]] = t[["split", "src_subject_id"]]
    takip_full = to_raw(t.cnn6_mcmjsw, t.impixsz6, t.spacing6) - to_raw(t.cnn0_mcmjsw, t.impixsz0, t.spacing0)
    repro = float(np.nanmax(np.abs(d.m_full - takip_full)))
    d = d.dropna(subset=["u", "e"])

    val, test = d[d.split == "val"], d[d.split == "test"].copy()
    tau = flag_threshold(val.u)
    test["flag"] = test.u > tau
    prim = flagged_mae_diff(test.e, test.flag, test.src_subject_id)
    verdict = interpret_change_reliability(prim["lo"], prim["hi"])
    rho = spearmanr(test.u, test.e).statistic
    big = test.e > BIG_MM
    auc_big = auc(big, test.u)
    rc = risk_coverage(test.u, test.e, FRACTIONS)
    cb, ch = (capture(test.u, test.e, [0.05, 0.10, 0.20], c) for c in (BIG_MM, HUGE_MM))
    rho_single = spearmanr(test.u, np.maximum(test.u0, test.u6)).statistic
    f, nf = test[test.flag], test[~test.flag]

    L = ["# Değişim için \"emin değilim\" skoru\n",
         "_`scripts/29_degisim_guvenilirlik.py` ile üretildi. Ön kayıt: `docs/design/2026-11-02-ek-analizler-tasarim.md` "
         "(A; sonuçlar hesaplanmadan yazıldı). 6 modelin val/test takip dizlerindeki ölçümleri kullanıldı; yeniden eğitim yok._\n",
         "## Tanımlar\n",
         "- **u_Δ:** 6 modelin (tam model ve kat 0–4) aynı dizde ölçtüğü 4 yıllık değişimin (ham ölçek) standart sapması.",
         f"- **Eşik τ = {tau:.3f} mm:** val'deki {len(val)} dizin u_Δ'sının %95'lik dilimi.",
         "- **e_Δ:** |tam modelin değişimi − uzmanın değişimi|.",
         f"- Tekrar üretilebilirlik: tam modelin değişimi ile takip deneyindeki değişim arasındaki en büyük fark {repro:.2e} mm.\n",
         "## Birincil sonuç (test)\n",
         f"- İşaretli dizler: {prim['n_flagged']} (%{100 * prim['n_flagged'] / len(test):.1f}); MAE_Δ **{f.e.mean():.3f} mm**.",
         f"- İşaretsiz dizler: {prim['n_unflagged']}; MAE_Δ **{nf.e.mean():.3f} mm**.",
         f"- Fark **{prim['diff']:+.3f} mm**, %95 GA [{prim['lo']:+.3f}, {prim['hi']:+.3f}] (hasta düzeyinde bootstrap, 2000 tekrar).",
         f"- **Yorum: {verdict}**\n",
         "## İkincil sonuçlar (tanımlayıcı, test)\n",
         f"- Spearman(u_Δ, e_Δ) = {rho:.3f}.",
         f"- u_Δ'nın büyük değişim hatasını (e_Δ > {BIG_MM} mm, {int(big.sum())} diz) ayırt etme AUC'si: {auc_big:.3f}.",
         f"- u_Δ ile tek ziyaret skorlarının büyüğü arasındaki Spearman: {rho_single:.3f} (1'e yakınsa u_Δ yeni bilgi taşımıyor).\n",
         "### Risk–kapsam\n", "| Uzmana bırakılan en güvensiz dizler | Kalan diz | Kalan dizlerde MAE_Δ (mm) |", "|---|---|---|"]
    L += [f"| %{100 * x.fraction_referred:.0f} | {x.n_kept} | {x.mae_kept:.3f} |" for x in rc.itertuples()]
    L += ["", "### Büyük hataların yakalanması\n",
          f"| Uzmana bırakılan | Diz | e_Δ > {BIG_MM} mm yakalanan (/{int(big.sum())}) | Rastgele | "
          f"e_Δ > {HUGE_MM} mm yakalanan (/{int((test.e > HUGE_MM).sum())}) | Rastgele |", "|---|---|---|---|---|---|",
          f"| τ ile işaretlenen | {len(f)} | {int((f.e > BIG_MM).sum())} | {big.sum() * len(f) / len(test):.1f} | "
          f"{int((f.e > HUGE_MM).sum())} | {(test.e > HUGE_MM).sum() * len(f) / len(test):.1f} |"]
    L += [f"| en güvensiz %{100 * b.fraction_referred:.0f} | {b.n_referred} | {b.caught} | {b.by_chance:.1f} | {h.caught} | "
          f"{h.by_chance:.1f} |" for b, h in zip(cb.itertuples(), ch.itertuples())]
    L += ["", "## Sınırlılıklar\n",
          "- 6 model aynı mimaride ve aynı veriyle eğitildi; hepsinin birlikte yanıldığı değişimlerde u_Δ küçük kalır.",
          "- Uzmanın değişim ölçümünün de okuma hatası var; e_Δ'nın bir kısmı uzmandan gelir.",
          "- Val ve test dizleri daha önce takip ve güvensizlik deneylerinde kullanıldı; eşik yalnızca val'den.\n"]
    with open(os.path.join(ROOT, "reports/degisim_guvenilirlik.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(f"tau {tau:.4f}; flagged {prim['n_flagged']}/{len(test)}; MAE {f.e.mean():.3f} vs {nf.e.mean():.3f}")
    print("primary:", prim)
    print("verdict:", verdict)


if __name__ == "__main__":
    main()
