"""Follow-up (takip) experiment, evaluation: measured 4-year change of medial minimum JSW vs the OAI experts' change.

Pre-registered design: docs/design/2026-11-01-takip-deneyi-tasarim.md. Written before the measurements were seen.
  primary   : main set (val + test), knees both methods measured at both visits:
              MAE_change(CNN) - MAE_change(traditional, farther_tibia) with a patient-level paired bootstrap (2000, seed
              2026), worded by kneeoa.takip.interpret_primary
  secondary : traditional v2 rule, progression AUC difference, SRM, V06 single-visit accuracy by device group
              (manufacturer seen at V00 or not), subgroups (KL 0-1 / >= 2, incstps, unseen device), supporting set
              (train, fold models), lateral minimum (descriptive)

Outputs: reports/takip_change.md, reports/figures/takip_{scatter,bland_altman,roc}.png
"""
import os
import sys

import matplotlib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_curve

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.jsw_labels import LATERAL  # noqa: E402
from kneeoa.metrics import auc, lins_ccc, mae, paired_bootstrap  # noqa: E402
from kneeoa.takip import EVENT_MM, change_agreement, detection, head_to_head, interpret_primary, srm, to_raw  # noqa: E402

FIG = os.path.join(ROOT, "reports/figures")
METHODS = {"cnn": ("CNN", "cnn{v}_mcmjsw"), "alg3": ("Geleneksel (Alg. 3 kuralıyla, birincil)", "trad{v}_med_alg3"),
           "v2": ("Geleneksel (v2, Parça 1 raporundaki)", "trad{v}_med_v2")}


def fmt(x, nd=3):
    return "—" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"


def lateral_expert(d):
    """Expert lateral minimum (min of the 9 lateral profile points, full profile only), raw scale, per visit."""
    raw = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt"), sep="\t",
                      skiprows=[1], low_memory=False)
    raw = raw[raw.readprj.astype(str) == "16"].drop_duplicates(["src_subject_id", "side", "visit"])
    raw["lat_min"] = raw[LATERAL].min(axis=1).where(raw[LATERAL].notna().all(axis=1))
    lat = raw.set_index(["src_subject_id", "side", "visit"]).lat_min
    key = list(zip(d.src_subject_id, d.side))
    return (np.array([lat.get((s, k, "V00"), np.nan) for s, k in key]),
            np.array([lat.get((s, k, "V06"), np.nan) for s, k in key]))


def summary_rows(g):
    rows = []
    for m, (name, _) in METHODS.items():
        a = change_agreement(g.delta_mm, g[f"d_{m}"])
        det = detection(g.event, g[f"d_{m}"])
        rows.append({"Yöntem": name, "n": a["n"], "MAE_Δ": a["mae"], "Sapma": a["bias"],
                     "BA alt": a["loa_low"], "BA üst": a["loa_high"], "CCC_Δ": a["ccc"], "r_Δ": a["r"],
                     "SRM": srm(g[f"d_{m}"]), "AUC": det["auc"], "Duyarlılık": det["sens"], "Özgüllük": det["spec"]})
    return rows


def md(rows, cols, nd=3):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r[c]) if isinstance(r[c], (str, int, np.integer)) else fmt(r[c], nd)
                                     for c in cols) + " |")
    return out


def main():
    os.makedirs(FIG, exist_ok=True)
    d = pd.read_csv(os.path.join(ROOT, "data/processed/takip_measurements.csv"))
    seen = set(pd.read_csv(os.path.join(ROOT, "data/processed/images_v00.csv")).manufacturer.fillna("unknown"))
    for m, (_, col) in METHODS.items():
        for v in ("0", "6"):
            d[f"raw{v}_{m}"] = to_raw(d[col.format(v=v)], d[f"impixsz{v}"], d[f"spacing{v}"])
        d[f"d_{m}"] = d[f"raw6_{m}"] - d[f"raw0_{m}"]
    d["unseen_device"] = ~d.manufacturer6.isin(seen)
    d["event"] = d.event.astype(float)
    main_set, support = d[d.split.isin(["val", "test"])], d[d.split == "train"]
    common = lambda g: g.dropna(subset=["delta_mm", "d_cnn", "d_alg3", "d_v2"])  # noqa: E731

    # primary
    mc = common(main_set)
    prim = head_to_head(main_set, "delta_mm", "d_cnn", "d_alg3", "src_subject_id")
    verdict = interpret_primary(prim["lo"], prim["hi"])
    sec_v2 = head_to_head(main_set, "delta_mm", "d_cnn", "d_v2", "src_subject_id")
    ok = mc.dropna(subset=["event"])
    auc_diff = paired_bootstrap(ok.event.to_numpy(), -ok.d_cnn.to_numpy(), -ok.d_alg3.to_numpy(),
                                ok.src_subject_id.to_numpy(), auc)

    # coverage (both visits measured) per set and method
    cov = []
    for name, g in (("Ana (val + test)", main_set), ("Destekleyici (train)", support)):
        cov.append({"Küme": name, "Diz": len(g), "Kırpıntı iki ziyarette": int((g.usable0 & g.usable6).sum()),
                    **{METHODS[m][0]: int(g[f"d_{m}"].notna().sum()) for m in METHODS},
                    "Ortak (üç yöntem)": len(common(g))})

    # V06 single-visit accuracy by device group (main set, own measured knees)
    acc = []
    for grp, g in (("başlangıçta görülmüş üretici", main_set[~main_set.unseen_device]),
                   ("başlangıçta görülmemiş üretici", main_set[main_set.unseen_device])):
        for m, (name, _) in METHODS.items():
            ok6 = g.dropna(subset=["mjsw48", f"raw6_{m}"])
            acc.append({"Cihaz grubu": grp, "Yöntem": name, "n": len(ok6), "MAE V06": mae(ok6.mjsw48, ok6[f"raw6_{m}"]),
                        "CCC V06": lins_ccc(ok6.mjsw48, ok6[f"raw6_{m}"])})

    # subgroups (main set, common knees)
    subs = []
    for name, sel in [("KL 0–1", mc.xrkl.isin([0, 1])), ("KL ≥ 2", mc.xrkl >= 2), ("incstps = 0", mc.incstps0 == 0),
                      ("incstps = 1", mc.incstps0 == 1), ("V06 cihazı görülmüş", ~mc.unseen_device),
                      ("V06 cihazı görülmemiş", mc.unseen_device)]:
        g = mc[sel]
        subs.append({"Alt grup": name, "n": len(g), "Olay": int(g.event.sum()),
                     "MAE_Δ CNN": mae(g.delta_mm, g.d_cnn), "MAE_Δ geleneksel (Alg. 3)": mae(g.delta_mm, g.d_alg3),
                     "AUC CNN": auc(g.event, -g.d_cnn) if g.event.nunique() == 2 else np.nan,
                     "AUC geleneksel (Alg. 3)": auc(g.event, -g.d_alg3) if g.event.nunique() == 2 else np.nan})

    # lateral (descriptive): expert minimum of the lateral profile vs CNN lateral minimum / traditional lateral (alg3)
    e0, e6 = lateral_expert(d)
    d["d_lat_exp"] = e6 - e0
    d["d_lat_cnn"] = (to_raw(d.cnn6_lat_min, d.impixsz6, d.spacing6) - to_raw(d.cnn0_lat_min, d.impixsz0, d.spacing0))
    d["d_lat_alg3"] = (to_raw(d.trad6_lat_alg3, d.impixsz6, d.spacing6) - to_raw(d.trad0_lat_alg3, d.impixsz0, d.spacing0))
    lm = d[d.split.isin(["val", "test"])].dropna(subset=["d_lat_exp", "d_lat_cnn", "d_lat_alg3"])
    lat = [{"Yöntem": n, **{k: v for k, v in change_agreement(lm.d_lat_exp, lm[c]).items() if k in ("n", "mae", "bias", "ccc")}}
           for n, c in (("CNN", "d_lat_cnn"), ("Geleneksel (Alg. 3)", "d_lat_alg3"))]

    # figures (main set, common knees)
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.5), sharex=True, sharey=True)
    for a, m in zip(ax, ("cnn", "alg3")):
        a.scatter(mc.delta_mm, mc[f"d_{m}"], s=6, alpha=0.4)
        a.plot([-4, 3], [-4, 3], color="#444", lw=1)
        a.axhline(EVENT_MM, color="#c33", lw=0.8, ls="--")
        a.axvline(EVENT_MM, color="#c33", lw=0.8, ls="--")
        a.set(title=METHODS[m][0], xlabel="Uzman Δ (mm)", ylabel="Yöntem Δ (mm)", xlim=(-4, 3), ylim=(-4, 3))
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "takip_scatter.png"), dpi=130)
    plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for a, m in zip(ax, ("cnn", "alg3")):
        dd, mm = mc[f"d_{m}"] - mc.delta_mm, (mc[f"d_{m}"] + mc.delta_mm) / 2
        b, s = dd.mean(), dd.std(ddof=1)
        a.scatter(mm, dd, s=6, alpha=0.4)
        for y, ls in [(b, "-"), (b - 1.96 * s, "--"), (b + 1.96 * s, "--")]:
            a.axhline(y, color="#444", ls=ls, lw=1)
        a.set(title=METHODS[m][0], xlabel="Ortalama Δ (mm)", ylabel="Yöntem Δ − uzman Δ (mm)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "takip_bland_altman.png"), dpi=130)
    plt.close(fig)
    fig, a = plt.subplots(figsize=(5.5, 4.5))
    for m, (name, _) in METHODS.items():
        fpr, tpr, _ = roc_curve(ok.event.astype(int), -ok[f"d_{m}"])
        a.plot(fpr, tpr, label=f"{name} (AUC {auc(ok.event, -ok[f'd_{m}']):.3f})")
    a.plot([0, 1], [0, 1], color="#999", lw=1)
    a.set(title="Uzmanın ilerleme tanımını yakalama (Δ ≤ −0,7 mm)", xlabel="1 − özgüllük", ylabel="Duyarlılık")
    a.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "takip_roc.png"), dpi=130)
    plt.close(fig)

    cols = ["Yöntem", "n", "MAE_Δ", "Sapma", "BA alt", "BA üst", "CCC_Δ", "r_Δ", "SRM", "AUC", "Duyarlılık", "Özgüllük"]
    L = ["# Takip deneyi — 4 yıllık eklem boşluğu değişiminin ölçümü\n",
         "_`scripts/22_takip_evaluate.py` ile üretildi. Ön kayıt: `docs/design/2026-11-01-takip-deneyi-tasarim.md` "
         "(sonuçlar görülmeden yazıldı). CNN yeniden eğitilmedi; her diz iki ziyarette aynı modelle ölçüldü. Değişim "
         "(Δ = V06 − V00, medial minimum JSW) OAI ham ölçeğinde; her ziyaret kendi `impixsz / piksel aralığı` "
         "oranıyla çevrildi. Referans: OAI uzmanlarının iki okuması arasındaki değişim (proje 16)._\n",
         "## Kapsam (iki ziyarette de ölçülen dizler)\n",
         *md(cov, list(cov[0].keys())), "",
         "## Birincil sonuç (ön kayıt §9)\n",
         f"- Ana küme (val + test), üç yöntemin de iki ziyarette ölçtüğü {prim['n']} diz ({prim['n_groups']} hasta).",
         f"- MAE_Δ(CNN) − MAE_Δ(geleneksel, Alg. 3) = **{prim['diff']:+.3f} mm**, %95 GA [{prim['lo']:+.3f}, "
         f"{prim['hi']:+.3f}] (hasta düzeyinde eşleştirilmiş bootstrap, 2000 tekrar).",
         f"- **Yorum: {verdict}**\n",
         "## Ana küme — ortak dizlerde değişim uyumu\n",
         "_MAE_Δ: yöntemin ölçtüğü değişimle uzmanın değişimi arasındaki ortalama mutlak fark (mm). Sapma ve BA "
         "sınırları: yöntem Δ − uzman Δ. SRM: ortalama Δ / Δ'nın standart sapması (değişime duyarlılık; uzmanın SRM'si "
         f"aynı dizlerde {srm(mc.delta_mm):.3f}). AUC/duyarlılık/özgüllük: uzmanın ilerleme tanımını (Δ ≤ −0,7 mm) "
         "yakalama._\n",
         *md(summary_rows(mc), cols), "",
         "## İkincil karşılaştırmalar (ana küme, tanımlayıcı)\n",
         f"- MAE_Δ(CNN) − MAE_Δ(geleneksel, v2) = {sec_v2['diff']:+.3f} mm, %95 GA [{sec_v2['lo']:+.3f}, {sec_v2['hi']:+.3f}].",
         f"- AUC(CNN) − AUC(geleneksel, Alg. 3) = {auc_diff['diff']:+.3f}, %95 GA [{auc_diff['lo']:+.3f}, "
         f"{auc_diff['hi']:+.3f}].\n",
         "## V06 tek seferlik doğruluk (ana küme), cihaza göre\n",
         "_Başlangıçta görülmemiş üreticiler: CNN'in eğitimde hiç görmediği cihazlar (GE Healthcare, Siemens, "
         "FUJIFILM Corporation)._\n",
         *md(acc, ["Cihaz grubu", "Yöntem", "n", "MAE V06", "CCC V06"]), "",
         "## Alt gruplar (ana küme, ortak dizler)\n",
         *md(subs, list(subs[0].keys())), "",
         "## Destekleyici küme (train dizleri, kat modelleri) — ortak dizler\n",
         *md(summary_rows(common(support)), cols), "",
         "## Lateral minimum (ana küme, tanımlayıcı)\n",
         "_Uzman: lateral profilin 9 noktasının minimumu (iki ziyarette tam profil). Geleneksel yöntem r1–r3 "
         "sütunlarının minimumunu aldığı için yapısal olarak dezavantajlı (Parça 1 notu)._\n",
         *md([{"Yöntem": r["Yöntem"], "n": r["n"], "MAE_Δ": r["mae"], "Sapma": r["bias"], "CCC_Δ": r["ccc"]} for r in lat],
             ["Yöntem", "n", "MAE_Δ", "Sapma", "CCC_Δ"]), "",
         "## Sınırlılıklar (ön kayıt §10)\n",
         "- Uzmanın değişimi de iki okumanın farkı ve kendi hatası var. Hiçbir yöntem uzman değişimiyle bu "
         "gürültüden daha iyi uyuşamaz.",
         "- `incstps` (ziyaretler arası konumlama tutarsızlığı) değişimi etkiler; alt grup olarak verildi.",
         "- Dört merkezde 4. yılda cihaz değişti. Bu hem uzmanın hem yöntemlerin ölçümünü etkileyebilir; "
         "değişimin bir kısmı cihaz farkı olabilir.",
         "- Test dizlerinin V00 görüntüleri Parça 1'de bir kez kullanıldı. Burada yeni bir soru (değişim) soruldu ve "
         "hiçbir seçim yapılmadı. Geleneksel yöntemin birincil kuralı (Alg. 3) V00 val sonucuna ve makale metnine "
         "göre, 4. yıl verisi görülmeden seçildi.",
         "- Tüm sonuçlar OAI içi.\n",
         "![Değişim saçılımı](figures/takip_scatter.png)\n",
         "![Bland–Altman (değişim)](figures/takip_bland_altman.png) ![ROC](figures/takip_roc.png)\n"]
    with open(os.path.join(ROOT, "reports/takip_change.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(pd.DataFrame(summary_rows(mc)).round(3).to_string(index=False))
    print("primary:", {k: round(v, 4) if isinstance(v, float) else v for k, v in prim.items()})
    print("verdict:", verdict)


if __name__ == "__main__":
    main()
