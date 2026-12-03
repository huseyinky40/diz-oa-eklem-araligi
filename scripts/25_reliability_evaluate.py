"""Uncertainty score, evaluation (pre-registered: docs/design/2026-11-01-guvenilirlik-skoru-tasarim.md).

Written before the six models' val/test measurements were seen.
  u  = SD of the six models' medial minimum JSW predictions; e = |full model - expert|
  tau = 95th percentile of u on labelled val V00 knees (fixed before test is looked at)
  primary   : test V00, MAE(u > tau) - MAE(u <= tau), patient-level bootstrap (2000, seed 2026) -> interpret_reliability
  secondary : Spearman(u, e), AUC of u for e > 0.5 mm, risk-coverage, bone-on-bone knees, V06 (device groups),
              six-model mean vs full model, reproducibility of the stored full-model predictions
  added after the primary result was seen (2026-11-01, descriptive; threshold and verdict unchanged):
              how many large errors the flag and larger referral fractions catch, against a random pick

Outputs: reports/guvenilirlik_skoru.md, reports/figures/guvenilirlik_{risk_kapsam,dagilim}.png
"""
import os
import sys

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.metrics import auc, mae  # noqa: E402
from kneeoa.reliability import capture, flag_threshold, flagged_mae_diff, interpret_reliability, risk_coverage, spread  # noqa: E402
from kneeoa.takip import to_raw  # noqa: E402

FIG = os.path.join(ROOT, "reports/figures")
MODELS = ["m_full"] + [f"m_fold{k}" for k in range(5)]
FRACTIONS = [0.0, 0.01, 0.02, 0.05, 0.10, 0.20]
BIG_MM = 0.5
HUGE_MM = 1.0
SMALL_MM = 0.2
CAPTURE_FRACTIONS = [0.05, 0.10, 0.20, 0.50]


def main():
    os.makedirs(FIG, exist_ok=True)
    r = pd.read_csv(os.path.join(ROOT, "data/processed/reliability_preds.csv"))
    r["u"] = spread(r[MODELS].to_numpy())
    r["ens"] = r[MODELS].mean(axis=1)
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))[
        ["knee_id", "mcmjsw", "mask_mcmjsw", "mjswbb"]]
    v0 = r[r.visit == "V00"].merge(lab, on="knee_id")
    v0 = v0[v0.mask_mcmjsw == 1].copy()
    v0["e"], v0["e_ens"] = (v0.m_full - v0.mcmjsw).abs(), (v0.ens - v0.mcmjsw).abs()
    val, test = v0[v0.split == "val"], v0[v0.split == "test"].copy()
    tau = flag_threshold(val.u)
    test["flag"] = test.u > tau
    prim = flagged_mae_diff(test.e, test.flag, test.src_subject_id)
    verdict = interpret_reliability(prim["lo"], prim["hi"])
    rho = spearmanr(test.u, test.e).statistic
    big = test.e > BIG_MM
    auc_big = auc(big, test.u) if big.any() and (~big).any() else np.nan
    rc = risk_coverage(test.u, test.e, FRACTIONS)
    bb = test[test.mjswbb == 1]
    bb_pct = [float((test.u < x).mean() * 100) for x in bb.u]

    stored = pd.read_csv(os.path.join(ROOT, "data/processed/part1_cnn_preds.csv"))
    stored = stored[stored.source == "full"].set_index("knee_id").mcmjsw
    repro = (r[r.visit == "V00"].set_index("knee_id").m_full - stored.reindex(r[r.visit == "V00"].knee_id)).abs()

    tk = pd.read_csv(os.path.join(ROOT, "data/processed/takip_measurements.csv"))
    seen = set(pd.read_csv(os.path.join(ROOT, "data/processed/images_v00.csv")).manufacturer.fillna("unknown"))
    v6 = r[r.visit == "V06"].merge(tk[["knee_id", "mjsw48", "impixsz6", "spacing6", "manufacturer6"]], on="knee_id")
    v6["e"] = (to_raw(v6.m_full, v6.impixsz6, v6.spacing6) - v6.mjsw48).abs()
    v6["flag"] = v6.u > tau
    v6["unseen"] = ~v6.manufacturer6.isin(seen)
    v6ok = v6.dropna(subset=["e"])
    prim6 = flagged_mae_diff(v6ok.e, v6ok.flag, v6ok.src_subject_id)

    # figures
    fig, ax = plt.subplots(figsize=(5.5, 4.2))
    ax.plot(100 * rc.fraction_referred, rc.mae_kept, marker="o")
    ax.set(title="Risk–kapsam (test, V00)", xlabel="Uzmana bırakılan en güvensiz dizler (%)",
           ylabel="Kalan dizlerde MAE (mm)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "guvenilirlik_risk_kapsam.png"), dpi=130)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(5.5, 4.2))
    ax.scatter(test.u, test.e, s=6, alpha=0.4)
    ax.axvline(tau, color="#c33", ls="--", lw=1, label=f"τ = {tau:.3f} mm (val %95)")
    ax.set(title="Güvensizlik ve hata (test, V00)", xlabel="Güvensizlik u: 6 modelin standart sapması (mm)",
           ylabel="Tam modelin hatası |CNN − uzman| (mm)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "guvenilirlik_dagilim.png"), dpi=130)
    plt.close(fig)

    f, nf = test[test.flag], test[~test.flag]
    L = ["# \"Emin değilim\" diyebilen CNN — güvensizlik skoru\n",
         "_`scripts/25_reliability_evaluate.py` ile üretildi. Ön kayıt: `docs/design/2026-11-01-guvenilirlik-skoru-tasarim.md` "
         "(6 modelin val/test ölçümleri görülmeden yazıldı). Yalnızca 6 modelin hiçbirinin eğitimde görmediği val ve test "
         "dizleri kullanıldı; eşik yalnızca val'den belirlendi. Yeniden eğitim yok; raporlanan ölçüm Parça 1'deki gibi tam "
         "modelin ölçümü._\n",
         "## Tanımlar\n",
         "- **Güvensizlik skoru u:** 6 modelin (tam model ve kat 0–4) aynı dizdeki medial minimum JSW tahminlerinin standart sapması (mm).",
         f"- **Eşik τ = {tau:.3f} mm:** val'deki {len(val)} etiketli dizin u değerlerinin %95'lik dilimi. u > τ olan diz \"emin değilim\" diye işaretlenir.",
         "- **Hata e:** |tam model − uzman|.\n",
         "## Birincil sonuç (test, V00)\n",
         f"- İşaretli dizler: {prim['n_flagged']} (%{100 * prim['n_flagged'] / len(test):.1f}); MAE **{f.e.mean():.3f} mm**.",
         f"- İşaretsiz dizler: {prim['n_unflagged']}; MAE **{nf.e.mean():.3f} mm**.",
         f"- Fark **{prim['diff']:+.3f} mm**, %95 GA [{prim['lo']:+.3f}, {prim['hi']:+.3f}] (hasta düzeyinde bootstrap, 2000 tekrar).",
         f"- **Yorum: {verdict}**\n",
         "## İkincil sonuçlar (tanımlayıcı)\n",
         f"- u ile hata arasındaki sıra korelasyonu (Spearman, test): {rho:.3f}.",
         f"- u'nun büyük hatayı (e > {BIG_MM} mm, {int(big.sum())} diz) ayırt etme AUC'si (test): {auc_big:.3f}.",
         f"- Kemik kemiğe dizler (test, {len(bb)} diz): u yüzdelik yerleri {', '.join(f'%{p:.0f}' for p in bb_pct)}; "
         f"işaretlenen {int((bb.u > tau).sum())}/{len(bb)}; bu dizlerde tam modelin hatası ortalama {bb.e.mean():.2f} mm.",
         f"- 6 modelin ortalaması (topluluk), test MAE {test.e_ens.mean():.3f} mm; tam model {test.e.mean():.3f} mm.",
         f"- Tekrar üretilebilirlik: tam modelin bu betikle yeniden hesaplanan V00 tahminleri ile kayıtlı tahminler arasında en büyük fark {repro.max():.2e} mm.\n",
         "### Risk–kapsam (test, V00)\n",
         "| Uzmana bırakılan en güvensiz dizler | Kalan diz | Kalan dizlerde MAE (mm) |", "|---|---|---|"]
    for row in rc.itertuples():
        L.append(f"| %{100 * row.fraction_referred:.0f} | {row.n_kept} | {row.mae_kept:.3f} |")
    cb, ch = (capture(test.u, test.e, CAPTURE_FRACTIONS, cut) for cut in (BIG_MM, HUGE_MM))
    huge = test.e > HUGE_MM
    missed = test[huge & ~test.flag]
    L += ["", "### Büyük hataların yakalanması (test, V00) — sonradan eklenen tanımlayıcı analiz\n",
          "_Birincil sonuç görüldükten sonra, sonucu anlaşılır kılmak için eklendi (2026-11-01). Eşik τ ve yorum değişmedi. "
          "\"Rastgele\" sütunu, aynı sayıda dizin kurayla seçilmesi durumunda beklenen yakalama sayısıdır._\n",
          f"| Uzmana bırakılan | Diz | e > {BIG_MM} mm yakalanan (/{int(big.sum())}) | Rastgele | "
          f"e > {HUGE_MM} mm yakalanan (/{int(huge.sum())}) | Rastgele |", "|---|---|---|---|---|---|",
          f"| τ ile işaretlenen (%{100 * len(f) / len(test):.1f}) | {len(f)} | {int((f.e > BIG_MM).sum())} | "
          f"{big.sum() * len(f) / len(test):.1f} | {int((f.e > HUGE_MM).sum())} | {huge.sum() * len(f) / len(test):.1f} |"]
    for b, h in zip(cb.itertuples(), ch.itertuples()):
        L.append(f"| en güvensiz %{100 * b.fraction_referred:.0f} | {b.n_referred} | {b.caught} | {b.by_chance:.1f} | "
                 f"{h.caught} | {h.by_chance:.1f} |")
    L += ["", f"- İşaretli dizlerin %{100 * (f.e > BIG_MM).mean():.1f}'inde e > {BIG_MM} mm; bütün test dizlerinde %{100 * big.mean():.1f}.",
          f"- İşaretli {len(f)} dizin {int((f.e < SMALL_MM).sum())}'inde e < {SMALL_MM} mm (gereksiz uyarı).",
          f"- e > {HUGE_MM} mm olup işaretlenmeyen {len(missed)} diz: u değerleri "
          f"{', '.join(f'{x:.3f}' for x in sorted(missed.u))} mm (test medyanı {test.u.median():.3f} mm). "
          "6 model bu dizlerde aynı yanlış değerde birleşiyor."]
    L += ["", "### 4. yıl (V06) görüntüleri — val + test kohort dizleri\n",
          "| Cihaz grubu | Diz | İşaretlenen | MAE işaretli | MAE işaretsiz |", "|---|---|---|---|---|"]
    for name, g in (("başlangıçta görülmüş üretici", v6ok[~v6ok.unseen]), ("başlangıçta görülmemiş üretici", v6ok[v6ok.unseen]),
                    ("hepsi", v6ok)):
        fl = g[g.flag]
        L.append(f"| {name} | {len(g)} | {len(fl)} (%{100 * len(fl) / max(len(g), 1):.1f}) | "
                 f"{fl.e.mean() if len(fl) else float('nan'):.3f} | {g[~g.flag].e.mean():.3f} |")
    L += ["", f"- V06'da MAE(işaretli) − MAE(işaretsiz) = {prim6['diff']:+.3f} mm, %95 GA [{prim6['lo']:+.3f}, {prim6['hi']:+.3f}].\n",
          "## Sınırlılıklar (ön kayıt §7)\n",
          "- Kat modelleri train'in %80'iyle eğitildi ve modele özgü sabit kaymaları var; bu, u'ya bütün dizlerde ortak bir taban ekler.",
          "- 6 model aynı mimaride ve aynı veri havuzundan eğitildi; hepsinin birlikte yanıldığı durumlarda u küçük kalır.",
          "- Test dizlerinin V00 görüntüleri daha önce Parça 1'de kullanıldı; burada yeni bir soru soruldu ve seçimler yalnızca val'de yapıldı.",
          "- Referans OAI uzmanının ölçümü ve kendi hatası var.\n",
          "![Risk–kapsam](figures/guvenilirlik_risk_kapsam.png) ![Güvensizlik ve hata](figures/guvenilirlik_dagilim.png)\n"]
    with open(os.path.join(ROOT, "reports/guvenilirlik_skoru.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(f"tau {tau:.4f}; flagged {prim['n_flagged']}/{len(test)}; MAE flagged {f.e.mean():.3f} vs {nf.e.mean():.3f}")
    print("primary:", prim)
    print("verdict:", verdict)


if __name__ == "__main__":
    main()
