"""Leave-one-site-out evaluation (pre-registered: docs/design/2026-11-02-merkez-disi-dogrulama-tasarim.md).

Written before any leave-one-site-out result was seen.
  primary   : Part 1 test knees with a medial label: MAE(model that never saw the knee's site) - MAE(full model),
              medial mcmjsw (crop scale), patient-level paired bootstrap (2000, seed 2026) -> interpret_loco (δ 0.05 mm)
  secondary : per site, vs the paper's traditional method, difference in differences (unseen vs seen sites),
              CCC and Bland-Altman bias, all labelled knees of the unseen site, site x manufacturer

Output: reports/merkez_disi_dogrulama.md
"""
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.loco import MARGIN_MM, interpret_loco, loco_did  # noqa: E402
from kneeoa.metrics import bland_altman, lins_ccc, mae, paired_bootstrap  # noqa: E402

P = os.path.join(ROOT, "data/processed")
SITES = ["A", "B", "C", "D", "E"]


def boot(df, a, b):
    return paired_bootstrap(df.y.to_numpy(), df[a].to_numpy(), df[b].to_numpy(), df.src_subject_id.to_numpy(), mae)


def main():
    loco = pd.read_csv(os.path.join(P, "loco_preds.csv"))
    lab = pd.read_csv(os.path.join(P, "jsw_labels_v00.csv"))
    lab = lab[lab.mask_mcmjsw == 1][["knee_id", "mcmjsw"]].rename(columns={"mcmjsw": "y"})
    full = pd.read_csv(os.path.join(P, "part1_cnn_preds.csv"))
    full = full[full.source == "full"][["knee_id", "mcmjsw"]].rename(columns={"mcmjsw": "full"})
    trad = pd.read_csv(os.path.join(P, "part1_traditional_test_alg3.csv"))[["knee_id", "medial_min_mm"]].rename(
        columns={"medial_min_mm": "trad"})
    un = loco[loco.unseen][["knee_id", "src_subject_id", "split", "site", "mcmjsw"]].rename(columns={"mcmjsw": "unseen"})
    d = un.merge(lab, on="knee_id").merge(full, on="knee_id", how="left").merge(trad, on="knee_id", how="left")
    te = d[d.split == "test"].dropna(subset=["full"])

    prim = boot(te, "unseen", "full")
    verdict = interpret_loco(prim["lo"], prim["hi"])
    both = te.dropna(subset=["trad"])
    vs_trad = boot(both, "unseen", "trad")
    rows = loco[loco.split == "test"][["knee_id", "src_subject_id", "unseen", "mcmjsw"]].merge(te[["knee_id", "y", "full"]],
                                                                                              on="knee_id")
    did = loco_did(pd.DataFrame({"e_full": (rows.full - rows.y).abs(), "e_loco": (rows.mcmjsw - rows.y).abs(),
                                 "unseen": rows.unseen, "group": rows.src_subject_id}))
    ba = bland_altman(te.y, te.unseen)
    site_rows = rows.merge(te[["knee_id", "site"]], on="knee_id")
    site_did = [(s, loco_did(pd.DataFrame({"e_full": (g.full - g.y).abs(), "e_loco": (g.mcmjsw - g.y).abs(),
                                            "unseen": g.unseen, "group": g.src_subject_id})))
                for s, g in site_rows.groupby("site")]

    img = pd.read_csv(os.path.join(P, "images_v00.csv"))[["src_subject_id", "manufacturer"]].drop_duplicates("src_subject_id")
    man = (loco[loco.model_site == "A"][["src_subject_id", "site"]].drop_duplicates("src_subject_id")
           .merge(img, on="src_subject_id", how="left").assign(manufacturer=lambda x: x.manufacturer.fillna("bilinmiyor")))
    ct = pd.crosstab(man.site, man.manufacturer)

    hist = []
    for s in SITES:
        h = pd.read_csv(os.path.join(ROOT, f"data/models/jsw_cnn_loco/site_{s}_history.csv"))
        b = h[h.best].iloc[0]
        hist.append((s, int(b.epoch), len(h), float(b.val_mae_mcmjsw)))

    L = ["# Merkez dışı doğrulama: CNN, hiç görmediği OAI merkezinde de doğru ölçüyor mu?\n",
         "_`scripts/34_merkez_disi_egitim.py` ve `scripts/35_merkez_disi_degerlendirme.py` ile üretildi. Ön kayıt: "
         "`docs/design/2026-11-02-merkez-disi-dogrulama-tasarim.md` (modeller eğitilmeden yazıldı). Her merkez için bir CNN, "
         "o merkezin hiçbir dizini görmeden (eğitim ve erken durdurma dahil) Parça 1 ayarlarıyla eğitildi._\n",
         "## Modeller\n", "| Dışarıda bırakılan merkez | Seçilen epok | Koşulan epok | Val `mcmjsw` MAE (diğer merkezler) |",
         "|---|---|---|---|"]
    L += [f"| {s} | {be} | {n} | {v:.3f} |" for s, be, n, v in hist]
    L += ["", "## Birincil sonuç (Parça 1 test dizleri, medial)\n",
          f"- {len(te)} diz ({te.src_subject_id.nunique()} hasta). Her dizi, kendi merkezini hiç görmemiş model ölçtü.",
          f"- MAE: tam model (bütün merkezleri gördü) **{mae(te.y, te.full):.3f} mm**; görmediği merkez modeli "
          f"**{mae(te.y, te.unseen):.3f} mm**.",
          f"- Fark **{prim['diff']:+.3f} mm**, %95 GA [{prim['lo']:+.3f}, {prim['hi']:+.3f}]; kabul edilebilir kayıp payı "
          f"{MARGIN_MM} mm (hasta düzeyinde bootstrap, 2000 tekrar).",
          f"- **Yorum: {verdict}**",
          f"- **Dikkat:** Fark-içinde-fark {did['diff']:+.3f} mm [{did['lo']:+.3f}, {did['hi']:+.3f}]: merkez dışı modeller "
          "gördükleri merkezlerin dizlerinde de benzer ölçüde kötü. Kaybın büyük bölümü merkezi görmemekten değil, daha az "
          "veriyle eğitilmiş ve daha erken durmuş modellerden geliyor. Merkez başına dökümde merkeze özgü belirgin kayıp "
          "yalnızca B'de (röntgenlerinin çoğu film taraması).\n",
          "## Merkez başına (test)\n", "| Merkez | Diz | MAE tam model | MAE görmediği merkez | Fark | %95 GA |",
          "|---|---|---|---|---|---|"]
    for s in SITES:
        g = te[te.site == s]
        b = boot(g, "unseen", "full")
        L.append(f"| {s} | {len(g)} | {mae(g.y, g.full):.3f} | {mae(g.y, g.unseen):.3f} | {b['diff']:+.3f} | "
                 f"[{b['lo']:+.3f}, {b['hi']:+.3f}] |")
    L += ["", "## İkincil sonuçlar (tanımlayıcı)\n",
          f"- **Makaleyle kıyas** ({len(both)} test dizi, iki yöntemin de ölçtüğü): görmediği merkez modeli "
          f"{mae(both.y, both.unseen):.3f} mm, geleneksel yöntem (Alg. 3) {mae(both.y, both.trad):.3f} mm; fark "
          f"{vs_trad['diff']:+.3f} mm [{vs_trad['lo']:+.3f}, {vs_trad['hi']:+.3f}].",
          f"- **Veri miktarı etkisi ayrıldığında** (fark-içinde-fark; görmediği merkez − gördüğü merkezler, her test dizi için "
          f"5 model): {did['diff']:+.3f} mm [{did['lo']:+.3f}, {did['hi']:+.3f}]. Pozitif değer, kaybın daha az veriden "
          "değil merkezi görmemekten geldiğini gösterir.",
          "- **Merkez başına fark-içinde-fark** (sonradan eklenen döküm, 2026-11-02; aynı merkezin test dizlerinde, o merkezi "
          "görmemiş model ile gören 4 model karşılaştırılır; dizlerin zorluğu ve veri miktarı sabit): "
          + "; ".join(f"{s} {r['diff']:+.3f} [{r['lo']:+.3f}, {r['hi']:+.3f}]" for s, r in site_did) + " mm.",
          f"- **Uyum** (görmediği merkez, test): CCC {lins_ccc(te.y, te.unseen):.3f}; Bland–Altman sapması {ba['bias']:+.3f} mm "
          f"(sınırlar {ba['loa_low']:+.3f}, {ba['loa_high']:+.3f}).\n",
          "### Görmediği merkezin bütün etiketli dizleri (train + val + test)\n",
          "| Merkez | Diz | MAE görmediği merkez modeli |", "|---|---|---|"]
    for s in SITES:
        g = d[d.site == s]
        L.append(f"| {s} | {len(g)} | {mae(g.y, g.unseen):.3f} |")
    L += [f"| hepsi | {len(d)} | {mae(d.y, d.unseen):.3f} |", "", "### Merkezlerin cihaz bileşimi (V00, hasta sayısı)\n",
          "| Merkez | " + " | ".join(ct.columns) + " |", "|---|" + "---|" * len(ct.columns)]
    L += [f"| {s} | " + " | ".join(str(v) for v in row) + " |" for s, row in zip(ct.index, ct.to_numpy())]
    L += ["", "## Sınırlılıklar (ön kayıt §7)\n",
          "- 5 merkez de aynı OAI çekim protokolünü ve pozisyonlama düzeneğini kullandı; bu test \"başka OAI merkezi\" "
          "sorusunu cevaplar, \"her hastane\" sorusunu değil.",
          "- Merkez dışı modeller train'in ~%80'iyle eğitildi; fark-içinde-fark bu etkiyi ayırmaya çalışır.",
          "- E merkezi küçük; merkez başına güven aralıkları geniş.",
          "- Her model bir kez eğitildi; MPS üzerinde eğitim tam tekrarlanabilir olmayabilir.",
          "- Test dizleri daha önce Parça 1'de kullanıldı; burada yeni bir soru soruldu.\n"]
    with open(os.path.join(ROOT, "reports/merkez_disi_dogrulama.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("primary:", prim)
    print("verdict:", verdict)


if __name__ == "__main__":
    main()
