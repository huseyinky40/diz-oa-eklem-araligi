"""Part 1 evaluation (test split, run once): CNN vs the paper's traditional pipeline for mm JSW.

Outputs: reports/part1_jsw_measurement.md, reports/figures/part1_bland_altman_{cnn,traditional}.png,
         reports/figures/part1_scatter.png
"""
import os
import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.part1_eval import CCC_MIN, LIMITATIONS, evaluate_part1  # noqa: E402

FIG = os.path.join(ROOT, "reports/figures")


def md_table(df, cols, fmt=".3f"):
    head = "| " + " | ".join(cols.values()) + " |\n|" + "---|" * len(cols)
    rows = ["| " + " | ".join(f"{r[c]:{fmt}}" if isinstance(r[c], float) else str(r[c]) for c in cols) + " |"
            for _, r in df.iterrows()]
    return "\n".join([head] + rows)


def bland_altman_plot(y, p, title, path):
    d, m = p - y, (p + y) / 2
    bias, sd = d.mean(), d.std(ddof=1)
    fig, ax = plt.subplots(figsize=(5.5, 4))
    ax.scatter(m, d, s=6, alpha=0.4, color="#3b6ea5")
    for v, ls in [(bias, "-"), (bias - 1.96 * sd, "--"), (bias + 1.96 * sd, "--")]:
        ax.axhline(v, color="#444", ls=ls, lw=1)
    ax.set(title=title, xlabel="Ortalama (mm)", ylabel="Yöntem − OAI (mm)")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    os.makedirs(FIG, exist_ok=True)
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    lab = lab.merge(pd.read_csv(os.path.join(ROOT, "data/processed/knee_labels_v00.csv"))[["knee_id", "xrkl"]],
                    on="knee_id", how="left")
    cnn = pd.read_csv(os.path.join(ROOT, "data/processed/part1_cnn_preds.csv"))
    trad = pd.read_csv(os.path.join(ROOT, "data/processed/part1_traditional_test.csv"))
    crops = pd.read_csv(os.path.join(ROOT, "data/processed/knee_crops_v00.csv"))[["knee_id", "accession_number"]]
    im = pd.read_csv(os.path.join(ROOT, "data/processed/images_v00.csv"))[["accession_number", "manufacturer", "modality"]]
    images = crops.merge(im.drop_duplicates("accession_number"), on="accession_number", how="left")
    R = evaluate_part1(lab, cnn, trad, images)

    both = R["medial_both"]
    bland_altman_plot(both.mcmjsw, both.cnn_mcmjsw, "CNN — medial mJSW", os.path.join(FIG, "part1_bland_altman_cnn.png"))
    bland_altman_plot(both.mcmjsw, both.trad_med, "Geleneksel — medial mJSW",
                      os.path.join(FIG, "part1_bland_altman_traditional.png"))
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.5), sharex=True, sharey=True)
    for a, col, name in [(ax[0], "cnn_mcmjsw", "CNN"), (ax[1], "trad_med", "Geleneksel (makale)")]:
        a.scatter(both.mcmjsw, both[col], s=6, alpha=0.4)
        a.plot([0, 9], [0, 9], color="#444", lw=1)
        a.set(title=name, xlabel="OAI mcmjsw (mm)", ylabel="Ölçülen (mm)", xlim=(0, 9), ylim=(0, 9))
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "part1_scatter.png"), dpi=130)
    plt.close(fig)

    b, cov = R["bootstrap"], R["coverage"]
    cols = {"method": "Yöntem", "set": "Diz kümesi", "n": "n", "mae": "MAE", "rmse": "RMSE", "r": "r", "ccc": "CCC",
            "ba_bias": "BA sapma", "ba_loa_low": "BA alt", "ba_loa_high": "BA üst"}
    L = ["# Parça 1 — Eklem aralığının mm ölçümü: CNN ve makalenin geleneksel yöntemi (test)\n",
         "_`scripts/15_evaluate_part1.py` ile üretildi. Test kümesi bu analizde bir kez kullanıldı. Referans: OAI "
         "uzman ölçümü (proje 16), kırpıntı ölçeğinde. Birimler mm._\n",
         "## Kapsam\n",
         f"- Medial etiketi olan test dizi: {cov['n_labelled']}. CNN ölçebildi: {cov['n_cnn']}; geleneksel yöntem "
         f"ölçebildi: {cov['n_trad']} (%{100 * cov['n_trad'] / cov['n_labelled']:.1f}); ikisi birden: {cov['n_both']}.\n",
         "## Ana tablo — medial minimum JSW\n", md_table(R["main"], cols), "",
         "## Fark testi ve başarı kararı\n",
         f"- MAE(CNN) − MAE(geleneksel) = **{b['diff']:+.3f} mm**, %95 GA [{b['lo']:+.3f}, {b['hi']:+.3f}] "
         "(hasta düzeyinde eşleştirilmiş bootstrap, 2000 tekrar; negatif = CNN daha iyi).",
         f"- CCC(CNN, aynı dizler) = {R['ccc_cnn']:.3f} (eşik {CCC_MIN}).",
         f"- **Karar (tasarım 7.5): {'SAĞLANDI' if R['verdict'] else 'SAĞLANMADI'}** — ölçüt: fark aralığı tamamen "
         f"0'ın altında ve CCC(CNN) ≥ {CCC_MIN}.\n",
         "## Lateral (OAI lateral profilinin minimumu, tam profili olan dizler)\n", md_table(R["lateral"], cols), "",
         "## CNN — profil noktalarına göre MAE\n",
         md_table(R["profile"], {"target": "Hedef", "n": "n", "mae": "MAE"}), "",
         "## Alt gruplar (medial)\n",
         md_table(R["subgroups"], {"group": "Grup", "n": "n", "trad_coverage": "Geleneksel kapsam",
                                   "n_both": "İkisi de ölçtü", "mae_cnn_both": "MAE CNN (ortak)",
                                   "mae_trad_both": "MAE geleneksel (ortak)", "mae_cnn_all": "MAE CNN (tümü)"}),
         "",
         "_Swissray satırı: bu cihazda OAI `impixsz` ile DICOM piksel boyutu %11,6 farklı; mutlak mm değerleri "
         "hangi piksel boyutunun doğru olduğuna bağlıdır (`reports/part1_scale_check.md`)._\n",
         "## Kemik kemiğe dizler (`mjswbb = 1`, OAI mJSW = 0)\n", md_table(R["bone_on_bone"], cols), "",
         "## Sınırlılıklar\n", *[f"- {x}" for x in LIMITATIONS], "",
         "![Saçılım](figures/part1_scatter.png)\n",
         "![Bland–Altman CNN](figures/part1_bland_altman_cnn.png) "
         "![Bland–Altman geleneksel](figures/part1_bland_altman_traditional.png)\n"]
    with open(os.path.join(ROOT, "reports/part1_jsw_measurement.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("verdict", R["verdict"], b, "ccc", R["ccc_cnn"])


if __name__ == "__main__":
    main()
