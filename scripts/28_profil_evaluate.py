"""Profile (profil) experiment, evaluation (pre-registered: docs/design/2026-11-01-profil-daralma-tasarim.md).

Written before any profile change was computed. Uses the follow-up experiment's measurements (same model per knee at
V00 and V06) and the OAI project-16 profile readings; nothing is retrained or tuned.
  primary   : val + test medial progressors with a complete medial profile:
              MAE(CNN change per location) - MAE(the knee's mean CNN change at every location) against the expert,
              patient-level paired bootstrap (2000, seed 2026) -> interpret_profile
  secondary : design section 6 (descriptive)

Outputs: reports/profil_daralma.md, reports/figures/profil_degisim.png
"""
import os
import sys

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.jsw_labels import LATERAL, MEDIAL  # noqa: E402
from kneeoa.metrics import mae, paired_bootstrap  # noqa: E402
from kneeoa.profil import argmin_agreement, expert_profile, interpret_profile, long_form, profile_changes  # noqa: E402
from kneeoa.takip import EVENT_MM, change_agreement, srm  # noqa: E402

FIG = os.path.join(ROOT, "reports/figures")


def shape_test(mask, d_exp, d_cnn, groups) -> dict:
    lf = long_form(d_exp[mask], d_cnn[mask], groups[mask])
    b = paired_bootstrap(lf.ref.to_numpy(), lf.profile.to_numpy(), lf.uniform.to_numpy(), lf.group.to_numpy(), mae)
    return {"knees": int(lf.knee.nunique()), "patients": int(lf.group.nunique()),
            "mae_profile": mae(lf.ref, lf.profile), "mae_uniform": mae(lf.ref, lf.uniform), **b}


def main():
    os.makedirs(FIG, exist_ok=True)
    t = pd.read_csv(os.path.join(ROOT, "data/processed/takip_measurements.csv"))
    raw = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt"), sep="\t",
                      skiprows=[1], low_memory=False)
    d = t[t.usable0 & t.usable6].reset_index(drop=True)
    for v, p in (("V00", "e0_"), ("V06", "e6_")):
        d = d.merge(expert_profile(raw, v, MEDIAL + LATERAL, p), on=["src_subject_id", "side"], how="left",
                    validate="1:1")
    mx, mc = profile_changes(d, MEDIAL)
    lx, lc = profile_changes(d, LATERAL)
    lat_delta = (d[[f"e6_{c}" for c in LATERAL]].min(axis=1, skipna=False)
                 - d[[f"e0_{c}" for c in LATERAL]].min(axis=1, skipna=False)).round(3)
    lat_prog = lat_delta <= EVENT_MM
    vt, tr, prog, g = d.split.isin(["val", "test"]), d.split == "train", d.event.astype(bool), d.src_subject_id

    prim = shape_test(vt & prog, mx, mc, g)
    verdict = interpret_profile(prim["lo"], prim["hi"])
    sec = [("Medial, ilerleyen (birincil)", "val + test", prim),
           ("Medial, bütün dizler", "val + test", shape_test(vt, mx, mc, g)),
           ("Medial, ilerlemeyen", "val + test", shape_test(vt & ~prog, mx, mc, g)),
           ("Lateral, lateral ilerleyen", "val + test", shape_test(vt & lat_prog, lx, lc, g)),
           ("Lateral, bütün dizler", "val + test", shape_test(vt, lx, lc, g)),
           ("Medial, ilerleyen", "train (kat modelleri)", shape_test(tr & prog, mx, mc, g))]

    loc_rows = []
    for comp, (x, c) in (("medial", (mx, mc)), ("lateral", (lx, lc))):
        ok = vt & x.notna().all(axis=1) & c.notna().all(axis=1)
        for col in x.columns:
            a = change_agreement(x.loc[ok, col], c.loc[ok, col])
            loc_rows.append({"loc": col, "comp": comp, "n": a["n"], "mae": a["mae"], "bias": a["bias"], "ccc": a["ccc"],
                             "srm_cnn": srm(c.loc[ok, col]), "srm_exp": srm(x.loc[ok, col])})
    am = {tol: argmin_agreement(mx[vt & prog], mc[vt & prog], tol) for tol in (0, 1)}

    # figure: mean change profile per location
    groups = [("Medial, ilerleyen", MEDIAL, mx, mc, vt & prog), ("Medial, ilerlemeyen", MEDIAL, mx, mc, vt & ~prog),
              ("Lateral, lateral ilerleyen", LATERAL, lx, lc, vt & lat_prog)]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    mean_rows = []
    for ax, (title, cols, x, c, mask) in zip(axes, groups):
        ok = mask & x.notna().all(axis=1) & c.notna().all(axis=1)
        pos = [int(col.lstrip("lj").replace("sw", "")) / 1000 for col in cols]
        mean_rows += [(title, col, int(ok.sum()), x.loc[ok, col].mean(), c.loc[ok, col].mean()) for col in cols]
        ax.plot(pos, x[ok].mean(), marker="o", label="Uzman")
        ax.plot(pos, c[ok].mean(), marker="s", label="CNN")
        ax.axhline(0, color="#999", lw=0.8)
        ax.set(title=f"{title} (n={int(ok.sum())})", xlabel="Konum (tibia genişliğine oran)")
    axes[0].set_ylabel("Ortalama 4 yıllık Δ (mm)")
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "profil_degisim.png"), dpi=130)
    plt.close(fig)

    L = ["# Daralmanın yeri: eklem boyunca 4 yıllık değişim profili\n",
         "_`scripts/28_profil_evaluate.py` ile üretildi. Ön kayıt: `docs/design/2026-11-01-profil-daralma-tasarim.md` "
         "(profil değişimleri hesaplanmadan yazıldı). Ölçümler takip deneyinden (her diz iki ziyarette aynı modelle); "
         "yeniden eğitim ya da ayar yok. Değişimler OAI ham ölçeğinde._\n",
         "## Tanımlar\n",
         "- **Profil:** OAI'nin sabit konumlarındaki eklem aralığı: medialde 7 (`jsw150`…`jsw300`), lateralde 9 "
         "(`ljsw700`…`ljsw900`) konum.",
         "- **Profil hatası:** konum başına |CNN Δ − uzman Δ|'nin ortalaması. **Tek ortalama hatası:** CNN'in o "
         "bölmedeki ortalama Δ'sı her konuma verildiğinde aynı hesap. Fark yalnızca **şekli** sınar.",
         "- **İlerleme:** medial, uzmanın en dar nokta Δ'sı ≤ −0,7 mm; lateral, uzmanın lateral profil en küçük değerinin "
         "Δ'sı ≤ −0,7 mm.\n",
         "## Birincil sonuç (val + test, medial ilerleyen dizler)\n",
         f"- {prim['knees']} diz ({prim['patients']} hasta). Profil hatası **{prim['mae_profile']:.3f} mm**, tek ortalama "
         f"hatası **{prim['mae_uniform']:.3f} mm**.",
         f"- Fark **{prim['diff']:+.3f} mm**, %95 GA [{prim['lo']:+.3f}, {prim['hi']:+.3f}] (hasta düzeyinde bootstrap, "
         "2000 tekrar).",
         f"- **Yorum: {verdict}**",
         "- **Dikkat:** Kazanç küçük. CNN'in ortalama değişim profili uzmanınkinden daha düz ve bazı konumlarda sistematik "
         "sapmalı (aşağıdaki \"Ortalama değişim profili\" tablosu).\n",
         "## Aynı test başka kümelerde (tanımlayıcı)\n",
         "| Küme | Diz grubu | Diz | Profil hatası | Tek ortalama hatası | Fark | %95 GA |", "|---|---|---|---|---|---|---|"]
    L += [f"| {n} | {s} | {r['knees']} | {r['mae_profile']:.3f} | {r['mae_uniform']:.3f} | {r['diff']:+.3f} | "
          f"[{r['lo']:+.3f}, {r['hi']:+.3f}] |" for n, s, r in sec]
    L += ["", "## En çok daralan konum (val + test, medial ilerleyen dizler)\n",
          f"- Uzman ile CNN'in en çok daralan konumu aynı: **%{100 * am[0]['rate']:.1f}** (şans düzeyi "
          f"%{100 * am[0]['chance']:.1f}); en fazla bir konum farkla: **%{100 * am[1]['rate']:.1f}** (şans düzeyi "
          f"%{100 * am[1]['chance']:.1f}); {am[0]['n']} diz.",
          "- Şans düzeyi: iki konum birbirinden bağımsız olsaydı, her iki tarafın kendi konum sıklıklarından beklenen oran.\n",
          "## Ortalama değişim profili (val + test)\n",
          "| Diz grubu | Konum | Diz | Uzman ort. Δ | CNN ort. Δ | CNN − uzman |", "|---|---|---|---|---|---|"]
    L += [f"| {g_} | `{col}` | {n} | {e:+.3f} | {c_:+.3f} | {c_ - e:+.3f} |" for g_, col, n, e, c_ in mean_rows]
    mp = {(g_, col): (e, c_) for g_, col, _, e, c_ in mean_rows}
    first, last = MEDIAL[0], MEDIAL[-1]
    ge = mp[("Medial, ilerleyen", last)][0] - mp[("Medial, ilerleyen", first)][0]
    gc = mp[("Medial, ilerleyen", last)][1] - mp[("Medial, ilerleyen", first)][1]
    L += ["", f"- Medial ilerleyen dizlerde ortalama Δ, `{first}`'dan `{last}`'e uzmanda {ge:+.3f} mm, CNN'de {gc:+.3f} mm "
          "değişiyor (pozitif: `jsw300`'de `jsw150`'ye göre daha az daralma).\n",
          "## Konum başına uyum (val + test, tam profilli bütün dizler)\n",
          "| Konum | Bölme | Diz | MAE_Δ (mm) | Sapma | CCC_Δ | SRM CNN | SRM uzman |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| `{r['loc']}` | {r['comp']} | {r['n']} | {r['mae']:.3f} | {r['bias']:+.3f} | {r['ccc']:.3f} | "
          f"{r['srm_cnn']:.3f} | {r['srm_exp']:.3f} |" for r in loc_rows]
    L += ["", "## Sınırlılıklar (ön kayıt §8)\n",
          "- CNN'in konum tahminleri aynı ağın çıktıları ve birbirine bağlı; profil şeklinin bir kısmı CNN'in öğrendiği "
          "tipik şekilden gelebilir (bu yüzden en çok daralan konum için şans düzeyi verildi).",
          "- Tek ortalama kıyası yalnızca şekli sınar; toplam daralmanın doğruluğu takip deneyinde ölçüldü.",
          "- Uzmanın konum ölçümlerinin de okuma hatası var; konum başına değişim en dar nokta değişiminden daha gürültülü olabilir.",
          "- val + test dizleri daha önce takip deneyinde ve güvensizlik skorunda kullanıldı; burada yeni bir soru soruldu.",
          "- Makalenin geleneksel yöntemi profil ölçmediği için bu deneyde karşılaştırılamadı.",
          "- Sonuçlar OAI içi.\n",
          "![Ortalama değişim profili](figures/profil_degisim.png)\n"]
    with open(os.path.join(ROOT, "reports/profil_daralma.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("primary:", prim)
    print("verdict:", verdict)


if __name__ == "__main__":
    main()
