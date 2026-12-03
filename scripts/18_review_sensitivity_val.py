"""Sensitivity analyses after the independent review (2026-10-31), on train/val only: the test split is never read.

1. Part 1, traditional arm (chosen configuration, 100 mm / 224 px), val:
   (a) re-run with the paper's Algorithm 3 lines 7-10 ("farther tibia edge"), which the reported run (v2)
       lacked; the v2 rule is re-run alongside to confirm the setup reproduces the stored v2 measurements;
   (b) v2 and (a) after removing the constant offset and after a linear recalibration, both fitted on val
       itself (in-sample: the most favourable case for the traditional method).
2. Part 2, val: G restricted to the 18 CNN mm columns (the variant spec 13.2 allows) instead of mm + 10
   embedding PCs, because the PCs of train knees (5 fold models) and of val/test knees (full model) are not
   in one feature space. Diagnostics of that problem on train, and two data-source checks (positioning flag,
   device change V00 -> V06) on train + val.

Outputs: reports/review_sensitivity_val.md, data/processed/part1_traditional_val_farther.csv
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.metrics import auc, mae, paired_bootstrap  # noqa: E402
from kneeoa.prognosis import feature_sets, select_and_predict  # noqa: E402
from kneeoa.traditional.dexined import load_dexined  # noqa: E402
from kneeoa.traditional.pipeline import make_template, measure_jsw_traditional  # noqa: E402

FOV, PX, N_TEMPLATE = 100, 224, 50                      # chosen configuration and template size (scripts/13)
WEIGHTS = os.path.join(ROOT, "data/models/dexined/DexiNed_BIPED_10.pth")
OUT_CSV = os.path.join(ROOT, "data/processed/part1_traditional_val_farther.csv")
PCS = [f"g_pc{i}" for i in range(1, 11)]


def traditional_val(lab):
    """v2 rule and farther-tibia rule on val; reuses OUT_CSV if present."""
    if os.path.exists(OUT_CSV):
        print(f"reusing {OUT_CSV}", flush=True)
        return pd.read_csv(OUT_CSV)
    k0 = lab[(lab.split == "train") & (lab.xrkl == 0)].sort_values("knee_id")
    gap_mm = float(k0.mcmjsw.median())
    tpl = make_template([(os.path.join(ROOT, f), k) for f, k in zip(k0.head(N_TEMPLATE).crop_file, k0.head(N_TEMPLATE).knee)])
    model = load_dexined(WEIGHTS, "mps" if torch.backends.mps.is_available() else "cpu")
    out = []
    for r in lab[lab.split == "val"].sort_values("knee_id").itertuples():
        for rule, farther in (("v2", False), ("farther", True)):
            m = measure_jsw_traditional(os.path.join(ROOT, r.crop_file), r.knee, PX, model, tpl, gap_mm, FOV, farther)
            out.append({"knee_id": r.knee_id, "src_subject_id": r.src_subject_id, "rule": rule, **m})
    v = pd.DataFrame(out)
    v.to_csv(OUT_CSV, index=False)
    return v


def part1(lab):
    val = lab[lab.split == "val"][["knee_id", "src_subject_id", "mcmjsw", "xrkl"]]
    stored = pd.read_csv(os.path.join(ROOT, "data/processed/part1_traditional_val.csv"))
    stored = stored[(stored.fov_mm == FOV) & (stored.out_px == PX)].set_index("knee_id").medial_min_mm
    v = traditional_val(lab)
    w = v.pivot(index="knee_id", columns="rule", values="medial_min_mm")
    s = stored.reindex(w.index)
    same = ((w.v2 - s).abs() < 1e-9) | (w.v2.isna() & s.isna())
    cnn = pd.read_csv(os.path.join(ROOT, "data/processed/part1_cnn_preds.csv"))
    cnn = cnn[(cnn.split == "val") & (cnn.source == "full")].set_index("knee_id").mcmjsw
    d = val.set_index("knee_id").join(w).assign(cnn=cnn)
    L = ["## 1. Parça 1 — geleneksel yöntem (val, seçilen yapılandırma 100 mm / 224 px)\n",
         f"- Kurulum kontrolü: v2 kuralı yeniden çalıştırıldığında kayıtlı v2 val ölçümleriyle aynı sonucu veren diz "
         f"oranı **%{100 * same.mean():.1f}** ({int(same.sum())}/{len(same)}).",
         "- \"Uzak tibia\" = makalenin Algoritma 3, satır 7–10: tibia kenarının altında, ondan en fazla "
         "`gap_benchmark` uzakta, femurdan en fazla 2 × `gap_benchmark` uzakta ve yarım bölge boyunca onunla "
         "birlikte ilerleyen bir kenar varsa tibia kenarı olur (en uzaktaki seçilir). v2 bu kural olmadan çalıştı.\n",
         "| Kural | Kapsam | Ölçülen | MAE (kendi) | Sapma (kendi) | Ortak dizler | MAE (ortak) | CNN MAE (ortak) |",
         "|---|---|---|---|---|---|---|---|"]
    both = d.v2.notna() & d.farther.notna() & d.cnn.notna()
    for rule in ("v2", "farther"):
        got = d[rule].notna()
        L.append(f"| {rule} | %{100 * got.mean():.1f} | {int(got.sum())} | {mae(d.mcmjsw[got], d[rule][got]):.3f} | "
                 f"{(d[rule][got] - d.mcmjsw[got]).mean():+.3f} | {int(both.sum())} | "
                 f"{mae(d.mcmjsw[both], d[rule][both]):.3f} | {mae(d.mcmjsw[both], d.cnn[both]):.3f} |")
    L += ["", "**Sapma, KL derecesine göre (val, kendi ölçtüğü dizler):**\n",
          "| KL | v2 sapma | uzak tibia sapma |", "|---|---|---|"]
    for k, h in d.groupby("xrkl"):
        L.append(f"| {int(k)} | " + " | ".join(f"{(h[r] - h.mcmjsw)[h[r].notna()].mean():+.2f}" for r in ("v2", "farther")) + " |")
    L += ["", "**Kalibrasyon (val üzerinde val'e uydurulmuş, yani geleneksel yöntem için en iyimser durum):**\n",
          "| Kural | n | Ham MAE | Sabit sapma giderilmiş MAE | Doğrusal kalibrasyon MAE (eğim) | CNN MAE (aynı dizler) |",
          "|---|---|---|---|---|---|"]
    for rule in ("v2", "farther"):
        got = d[rule].notna() & d.cnn.notna()
        y, p = d.mcmjsw[got].to_numpy(), d[rule][got].to_numpy()
        b, a = np.polyfit(p, y, 1)
        L.append(f"| {rule} | {int(got.sum())} | {mae(y, p):.3f} | {mae(y, p - (p - y).mean()):.3f} | "
                 f"{mae(y, a + b * p):.3f} ({b:.2f}) | {mae(y, d.cnn[got].to_numpy()):.3f} |")
    return L


def part2():
    cohort = pd.read_csv(os.path.join(ROOT, "data/processed/part2_cohort.csv"))
    feats = pd.read_csv(os.path.join(ROOT, "data/processed/part2_features.csv"))
    d = feats.merge(cohort[["knee_id", "src_subject_id", "mjsw0", "event", "delta_mm"]], on="knee_id", validate="1:1")
    d = d[d.split != "test"].reset_index(drop=True)                 # the test split is never used here
    sets = feature_sets(list(feats.columns), os.path.join(ROOT, "data/processed/feature_dictionary.csv"))
    g_mm = [c for c in sets["B+G"] if c.startswith("g_") and c not in PCS]
    assert len(g_mm) == 18, g_mm
    sets["A+Gmm"], sets["B+Gmm"] = sets["A"] + g_mm, sets["B"] + g_mm

    tr = d[d.split == "train"]
    acc = cross_val_score(make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)), tr[PCS], tr.g_source, cv=5).mean()
    share = {p: 1 - tr.groupby("g_source")[p].transform(lambda x: x - x.mean()).var() / tr[p].var() for p in PCS}
    bias = {s: (g.g_mcmjsw - g.mjsw0).mean() for s, g in d.groupby("g_source")}
    L = ["## 2. Parça 2 — G özelliklerinin train ve val/test arasındaki tutarsızlığı\n",
         "**Teşhis (train dizleri):**\n",
         f"- 10 gömme bileşeni, train dizinin hangi kat modelinden geldiğini %{100 * acc:.1f} doğrulukla ele veriyor "
         "(5 sınıf, şans %20; 5 katlı çapraz doğrulama). Yani bileşenler kat modeline göre farklı şeyler ölçüyor.",
         "- Her bileşenin varyansında kat modelinin payı: " + ", ".join(f"{p[2:]} {v:.2f}" for p, v in share.items()) + ".",
         "- mm tahminlerinde de kat modeline özgü kayma var: ortalama `g_mcmjsw − mjsw0` = "
         + ", ".join(f"{s} {v:+.3f}" for s, v in bias.items()) + " mm (`full` = val dizleri).\n",
         "**Duyarlılık (val):** G yalnızca 18 mm sütunuyla (tasarım 13.2'nin izin verdiği değişken). Modeller "
         "ana analizle aynı kurallarla train'de ayarlandı ve tür seçimi val'de yapıldı; bu yüzden val sayıları "
         "her set için biraz iyimser.\n",
         "| Set | Özellik | val AUC (ikili) | val MAE (sürekli, mm) |", "|---|---|---|---|"]
    va = d.split == "val"
    yb, yr, grp = d.event[va].astype(bool).to_numpy(), d.delta_mm[va].to_numpy(), d.src_subject_id[va].to_numpy()
    pb, pr = {}, {}
    for s in ["A", "A+G", "A+Gmm", "B", "B+G", "B+Gmm"]:
        pb[s] = select_and_predict(d, d.event.astype(bool), sets[s], "bin")["val_pred"]
        pr[s] = select_and_predict(d, d.delta_mm, sets[s], "reg")["val_pred"]
        L.append(f"| {s} | {len(sets[s])} | {auc(yb, pb[s]):.3f} | {mae(yr, pr[s]):.3f} |")
        print(s, round(auc(yb, pb[s]), 3), flush=True)
    L += ["", "| Karşılaştırma (val) | ΔAUC | %95 GA | ΔMAE (mm) | %95 GA |", "|---|---|---|---|---|"]
    for a, b in [("B+G", "B"), ("B+Gmm", "B"), ("A+G", "A"), ("A+Gmm", "A")]:
        da, dm = paired_bootstrap(yb, pb[a], pb[b], grp, auc), paired_bootstrap(yr, pr[a], pr[b], grp, mae)
        L.append(f"| {a} − {b} | {da['diff']:+.3f} | [{da['lo']:+.3f}, {da['hi']:+.3f}] | "
                 f"{dm['diff']:+.3f} | [{dm['lo']:+.3f}, {dm['hi']:+.3f}] |")
    L += ["", f"_Val: {int(va.sum())} diz, {int(yb.sum())} olay. Hasta düzeyinde eşleştirilmiş bootstrap, 2000 tekrar._\n"]

    raw = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt"), sep="\t",
                      skiprows=[1], low_memory=False)
    raw = raw[raw.readprj.astype(str) == "16"]
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"), usecols=["knee_id", "side"])
    key = ["src_subject_id", "side"]
    v0 = raw[raw.visit == "V00"].drop_duplicates(key)[key + ["incstps", "impixsz"]]
    v6 = raw[raw.visit == "V06"].drop_duplicates(key)[key + ["impixsz"]].rename(columns={"impixsz": "px6"})
    c = d.merge(lab, on="knee_id").merge(v0, on=key, how="left").merge(v6, on=key, how="left")
    ev = c.groupby("incstps").event.mean()
    site = c.assign(changed=(c.impixsz - c.px6).abs() > 1e-4).groupby("site").agg(
        n=("event", "size"), changed=("changed", "mean"), delta=("delta_mm", "mean"), event=("event", "mean"))
    L += ["## 3. Veri kaynağı kontrolleri (train + val)\n",
          f"- V00 kaydındaki `incstps` (\"bir veya daha fazla ziyarette tutarsız konumlama\", NDA sözlüğü) dizlerin "
          f"%{100 * (c.incstps == 1).mean():.1f}'inde 1. Bu alan ziyaretler arası bir karşılaştırma olduğu için "
          "baseline JSW okumasının diğer ziyaretlerle birlikte yapıldığını gösteriyor. Olay oranı: "
          f"`incstps` = 0 → {ev.get(0.0, np.nan):.3f}, 1 → {ev.get(1.0, np.nan):.3f}.",
          "- Merkezlere göre V00 → V06 piksel boyutu (`impixsz`) değişimi ve ortalama değişim:\n",
          "| Merkez | Diz | `impixsz` değişen | Ortalama Δ (mm) | Olay oranı |", "|---|---|---|---|---|"]
    for s, r in site.iterrows():
        L.append(f"| {s} | {int(r.n)} | %{100 * r.changed:.1f} | {r.delta:+.3f} | {r.event:.3f} |")
    return L


def main():
    warnings.filterwarnings("ignore", message=".*encountered in matmul", category=RuntimeWarning)  # Accelerate BLAS
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    lab = lab[lab.mask_mcmjsw == 1].merge(
        pd.read_csv(os.path.join(ROOT, "data/processed/knee_labels_v00.csv"))[["knee_id", "xrkl"]], on="knee_id", how="left")
    L = ["# Bağımsız inceleme sonrası duyarlılık analizleri (yalnızca train ve val)\n",
         "_`scripts/18_review_sensitivity_val.py` ile üretildi (2026-10-31). Test kümesi bu analizlerde hiç "
         "okunmadı. Önceden belirlenmiş ana sonuçlar `reports/part1_jsw_measurement.md` ve "
         "`reports/part2_prognosis.md`'dedir; buradakiler sonradan yapılmış ek analizlerdir._\n"]
    L += part1(lab) + [""] + part2()
    with open(os.path.join(ROOT, "reports/review_sensitivity_val.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
