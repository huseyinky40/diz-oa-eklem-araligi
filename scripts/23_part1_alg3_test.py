"""Part 1 supplementary (post-hoc) analysis: the traditional pipeline WITH the paper's Algorithm 3 lines 7-10 rule
(farther_tibia=True) on the Part 1 test knees, evaluated exactly like scripts/15.

Second use of the test split, approved by the user on 2026-11-01 and logged in docs/research_log.md before running.
Nothing is selected or tuned; the pre-specified Part 1 result (rule off, reports/part1_jsw_measurement.md) stays
primary and is shown next to this one.

Outputs: data/processed/part1_traditional_test_alg3.csv, reports/part1_traditional_alg3_ek.md
"""
import os
import sys
import time

import pandas as pd
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.part1_eval import CCC_MIN, evaluate_part1  # noqa: E402
from kneeoa.traditional.dexined import load_dexined  # noqa: E402
from kneeoa.traditional.pipeline import measure_jsw_traditional, reference_from_train  # noqa: E402

FOV, PX = 100, 224
WEIGHTS = os.path.join(ROOT, "data/models/dexined/DexiNed_BIPED_10.pth")
OUT = os.path.join(ROOT, "data/processed/part1_traditional_test_alg3.csv")


def main():
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    lab = lab.merge(pd.read_csv(os.path.join(ROOT, "data/processed/knee_labels_v00.csv"))[["knee_id", "xrkl"]],
                    on="knee_id", how="left")
    lk = lab[lab.mask_mcmjsw == 1]
    if os.path.exists(OUT):
        new = pd.read_csv(OUT)
        print(f"reusing {OUT}")
    else:
        gap_mm, tpl = reference_from_train(lk)
        model = load_dexined(WEIGHTS, "mps" if torch.backends.mps.is_available() else "cpu")
        test = lk[lk.split == "test"].sort_values("knee_id")        # the knees scripts/13 measured on test
        rows, t0 = [], time.time()
        for r in test.itertuples():
            m = measure_jsw_traditional(os.path.join(ROOT, r.crop_file), r.knee, PX, model, tpl, gap_mm, FOV, True)
            rows.append({"knee_id": r.knee_id, "src_subject_id": r.src_subject_id, "split": r.split,
                         "fov_mm": FOV, "out_px": PX, "farther_tibia": True, **m})
        new = pd.DataFrame(rows)
        new.to_csv(OUT, index=False)
        print(f"measured {len(new)} test knees ({time.time() - t0:.0f} s), gap benchmark {gap_mm:.3f} mm")

    old = pd.read_csv(os.path.join(ROOT, "data/processed/part1_traditional_test.csv"))
    cnn = pd.read_csv(os.path.join(ROOT, "data/processed/part1_cnn_preds.csv"))
    crops = pd.read_csv(os.path.join(ROOT, "data/processed/knee_crops_v00.csv"))[["knee_id", "accession_number"]]
    im = pd.read_csv(os.path.join(ROOT, "data/processed/images_v00.csv"))[["accession_number", "manufacturer", "modality"]]
    images = crops.merge(im.drop_duplicates("accession_number"), on="accession_number", how="left")
    R = {name: evaluate_part1(lab, cnn, t, images) for name, t in (("old", old), ("new", new))}

    def row(name, label):
        m, b, c = R[name]["main"], R[name]["bootstrap"], R[name]["coverage"]
        cnn_r, tr = m.iloc[0], m.iloc[1]
        return (f"| {label} | {c['n_trad']} (%{100 * c['n_trad'] / c['n_labelled']:.1f}) | {c['n_both']} | "
                f"{cnn_r.mae:.3f} | {tr.mae:.3f} | {tr.ba_bias:+.3f} | {cnn_r.ccc:.3f} | {tr.ccc:.3f} | "
                f"{b['diff']:+.3f} [{b['lo']:+.3f}, {b['hi']:+.3f}] | {'SAĞLANDI' if R[name]['verdict'] else 'SAĞLANMADI'} |")

    L = ["# Parça 1 — Ek analiz: geleneksel yöntem, makalenin Algoritma 3 kuralıyla (test)\n",
         "_`scripts/23_part1_alg3_test.py` ile üretildi (2026-11-01). **Sonradan yapılmış ek analiz; test kümesinin ikinci "
         "kullanımı** (kullanıcı onayı ve ölçümden önceki kayıt: `docs/research_log.md`). Hiçbir ayar ya da seçim "
         "yapılmadı. Önceden belirlenmiş sonuç `reports/part1_jsw_measurement.md`'dedir ve birincil olarak kalır._\n",
         "- Değişen tek şey: tibia kenarı için daha uzaktaki geçerli kenarın seçilmesi (makale, Algoritma 3, satır 7–10). "
         "Bu kural ilk uygulamada eksikti; bağımsız inceleme buldu (2026-10-31).",
         "- Yapılandırma (100 mm / 224 piksel), referanslar (train KL 0) ve değerlendirme kodu önceden belirlenmiş "
         "analizle aynı. CNN tahminleri değişmedi.\n",
         "## Medial minimum JSW, test\n",
         "| Geleneksel yöntem | Ölçebildiği diz | Ortak diz | MAE CNN | MAE geleneksel | Geleneksel sapma | CCC CNN | "
         "CCC geleneksel | Fark (CNN − geleneksel) [%95 GA] | Karar (tasarım 7.5) |",
         "|---|---|---|---|---|---|---|---|---|---|",
         row("old", "Kuralsız — önceden belirlenmiş (birincil)"), row("new", "Kurallı — ek analiz"), "",
         f"_Karar ölçütü: fark aralığı tamamen 0'ın altında ve CCC(CNN) ≥ {CCC_MIN}. Ortak dizler iki satırda farklı "
         "olabilir, çünkü kural geleneksel yöntemin hangi dizleri ölçebildiğini değiştirebilir._\n",
         "## KL derecesine göre (ortak dizler)\n",
         "| Grup | Kuralsız: kapsam | Kuralsız: MAE geleneksel | Kurallı: kapsam | Kurallı: MAE geleneksel | MAE CNN (kurallı ortak) |",
         "|---|---|---|---|---|---|"]
    so, sn = R["old"]["subgroups"].set_index("group"), R["new"]["subgroups"].set_index("group")
    for g in ["KL 0–1", "KL 2", "KL 3–4"]:
        L.append(f"| {g} | %{100 * so.loc[g, 'trad_coverage']:.1f} | {so.loc[g, 'mae_trad_both']:.3f} | "
                 f"%{100 * sn.loc[g, 'trad_coverage']:.1f} | {sn.loc[g, 'mae_trad_both']:.3f} | {sn.loc[g, 'mae_cnn_both']:.3f} |")
    lo, ln = R["old"]["lateral"], R["new"]["lateral"]
    L += ["", "## Lateral minimum (tanımlayıcı)\n",
          f"- Kuralsız: geleneksel MAE {lo.iloc[1].mae:.3f} mm (n = {int(lo.iloc[1].n)}); kurallı: {ln.iloc[1].mae:.3f} mm "
          f"(n = {int(ln.iloc[1].n)}); CNN aynı dizlerde {ln.iloc[0].mae:.3f} mm.\n",
          "## Not\n",
          "- Bu ek analiz makalenin yöntemine karşı daha adil bir karşılaştırma sunar; makalenin yazarlarının kodu "
          "olmadığı için yine de bizim yeniden uygulamamızdır."]
    with open(os.path.join(ROOT, "reports/part1_traditional_alg3_ek.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L[7:10]))


if __name__ == "__main__":
    main()
