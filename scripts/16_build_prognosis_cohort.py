"""Part 2 cohort and features: 4-year medial mJSW loss (V00 -> V06) and the four pre-specified feature sets.

Needs the Part 1 CNN outputs (scripts/14). Image features G come from out-of-fold models for train knees
and from the full model for val/test knees; the embedding PCA is fit on train knees only.

Outputs: data/processed/part2_cohort.csv, data/processed/part2_features.csv, reports/part2_cohort.md
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.prognosis import EVENT_MM, build_cohort, feature_sets, g_features  # noqa: E402

FD = os.path.join(ROOT, "data/processed/feature_dictionary.csv")


def main():
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    jsw = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt"), sep="\t",
                      skiprows=[1], low_memory=False, dtype={"readprj": str})
    cohort = build_cohort(lab, jsw)
    ml = pd.read_csv(os.path.join(ROOT, "data/processed/knees_v00_ml.csv"))
    preds = pd.read_csv(os.path.join(ROOT, "data/processed/part1_cnn_preds.csv"))
    emb = np.load(os.path.join(ROOT, "data/processed/part1_cnn_embed.npz"), allow_pickle=False)
    g = g_features(cohort, preds, {k: emb[k] for k in ("knee_id", "source", "embed")})
    assert g.drop(columns="knee_id").notna().all().all(), "a cohort knee has no image features"

    sets = feature_sets(list(ml.columns) + list(g.columns), FD)
    base_cols = sorted(set(sets["B"]), key=sets["B"].index)
    feats = cohort[["knee_id", "split"]].merge(ml[["knee_id"] + base_cols], on="knee_id", how="left").merge(g, on="knee_id")
    leak = {"mjsw0", "mjsw48", "delta_mm", "event"} & set(feats.columns)
    assert not leak, leak
    cohort.to_csv(os.path.join(ROOT, "data/processed/part2_cohort.csv"), index=False)
    feats.to_csv(os.path.join(ROOT, "data/processed/part2_features.csv"), index=False)

    per = cohort.groupby("split").agg(n=("event", "size"), events=("event", "sum"), rate=("event", "mean"),
                                      delta=("delta_mm", "mean"))
    L = ["# Parça 2 — Kohort ve özellik setleri\n",
         "_`scripts/16_build_prognosis_cohort.py` ile üretildi._\n",
         "## Kohort\n",
         "- Dahil: kullanılabilir baseline kırpıntısı olan, OAI proje 16 `mcmjsw` değeri hem V00'da hem V06'da "
         "(≈ 48. ay) olan dizler; V00'da `mcmjsw > 0`, kemik kemiğe değil (`mjswbb ≠ 1`), ölçülemedi bayrağı yok.",
         f"- Sonuç: `delta_mm = mjsw48 − mjsw0` (iki ham OAI okuması); olay = `delta_mm ≤ {EVENT_MM}` mm.",
         f"- Toplam **{len(cohort)}** diz, **{int(cohort.event.sum())}** olay (%{100 * cohort.event.mean():.1f}).\n",
         "| Bölüm | Diz | Olay | Olay oranı | Ortalama değişim (mm) |", "|---|---|---|---|---|"]
    for s in ["train", "val", "test"]:
        r = per.loc[s]
        L.append(f"| {s} | {int(r.n)} | {int(r.events)} | {r.rate:.1%} | {r.delta:+.3f} |")
    L += ["", "## Özellik setleri (hepsi yalnızca baseline bilgisi)\n",
          "| Set | Özellik sayısı | Eksik değer içeren diz oranı |", "|---|---|---|"]
    for k, cols in sets.items():
        L.append(f"| {k} | {len(cols)} | {feats[cols].isna().any(axis=1).mean():.1%} |")
    L += ["", f"- A (klinik): {', '.join(sets['A'])}",
          f"- B'nin A'ya eklediği uzman ölçümleri: {', '.join(c for c in sets['B'] if c not in sets['A'])}",
          f"- G (görüntü): {', '.join(c for c in sets['A+G'] if c not in sets['A'])}",
          "- G, train dizileri için o dizi görmemiş kat modellerinden (çapraz üretim), val/test için tam modelden "
          "gelir; temsil PCA'sı yalnızca train dizileriyle kuruldu.",
          "- Hiçbir sette V06 değeri, `delta_mm` ya da olay bilgisi yok (betik bunu doğrular).\n"]
    with open(os.path.join(ROOT, "reports/part2_cohort.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(f"cohort {len(cohort)}, events {int(cohort.event.sum())}; features {feats.shape}")


if __name__ == "__main__":
    main()
