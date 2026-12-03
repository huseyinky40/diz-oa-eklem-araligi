"""Pain link (pre-registered: docs/design/2026-11-02-ek-analizler-tasarim.md, section B).

Written before any pain result was computed. Uses the follow-up experiment's measurements and per-knee WOMAC pain
(0-20) at V00 and V06. r = -Spearman(JSW change, pain change): positive = more narrowing with more pain.
  primary   : val + test knees measured by both methods with a pain change: r_CNN - r_traditional,
              patient-level bootstrap (2000, seed 2026) -> interpret_pain
  secondary : r_expert, r_CNN - r_expert, train knees, within-person (right minus left), mean pain change by
              each method's own progression call (change <= -0.7 mm)

Output: reports/agri_baglanti.md
"""
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.agri import assoc, assoc_diff, interpret_pain, knee_pain, within_person  # noqa: E402
from kneeoa.takip import EVENT_MM, to_raw  # noqa: E402

METHODS = [("d_cnn", "CNN"), ("d_trad", "Geleneksel (Alg. 3)"), ("d_exp", "Uzman")]


def main():
    t = pd.read_csv(os.path.join(ROOT, "data/processed/takip_measurements.csv"))
    t = t[t.usable0 & t.usable6].copy()
    t["d_cnn"] = to_raw(t.cnn6_mcmjsw, t.impixsz6, t.spacing6) - to_raw(t.cnn0_mcmjsw, t.impixsz0, t.spacing0)
    t["d_trad"] = to_raw(t.trad6_med_alg3, t.impixsz6, t.spacing6) - to_raw(t.trad0_med_alg3, t.impixsz0, t.spacing0)
    t["d_exp"] = t.delta_mm
    w = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_koos_womac01.txt"), sep="\t", skiprows=[1],
                    low_memory=False, usecols=["src_subject_id", "visit", "womac_pain_right", "womac_pain_left"])
    d = (t.merge(knee_pain(w, "V00", "pain0"), on=["src_subject_id", "side"], how="left", validate="1:1")
          .merge(knee_pain(w, "V06", "pain6"), on=["src_subject_id", "side"], how="left", validate="1:1"))
    d["dpain"] = d.pain6 - d.pain0
    main_set, train = d[d.split.isin(["val", "test"])], d[d.split == "train"]

    prim = assoc_diff(main_set, "d_cnn", "d_trad", "dpain", "src_subject_id")
    verdict = interpret_pain(prim["lo"], prim["hi"])
    both = main_set.dropna(subset=["d_cnn", "d_trad", "dpain"])
    vs_exp = assoc_diff(main_set, "d_cnn", "d_exp", "dpain", "src_subject_id")

    L = ["# Ağrıyla bağlantı: 4 yıllık daralma ve WOMAC ağrısındaki değişim\n",
         "_`scripts/30_agri_baglanti.py` ile üretildi. Ön kayıt: `docs/design/2026-11-02-ek-analizler-tasarim.md` (B; sonuçlar "
         "hesaplanmadan yazıldı). Ölçümler takip deneyinden; ağrı OAI WOMAC (diz başına, 0–20, yüksek = kötü)._\n",
         "## Tanımlar\n",
         "- **ΔAğrı:** 4. yıl − başlangıç WOMAC ağrısı. **ΔJSW:** 4 yıllık medial en dar nokta değişimi (ham ölçek).",
         "- **r = −Spearman(ΔJSW, ΔAğrı):** pozitif = daha çok daralan dizde ağrı daha çok artıyor.\n",
         "## Birincil sonuç (val + test)\n",
         f"- {prim['n']} diz ({prim['n_groups']} hasta), iki yöntemin de ölçtüğü ve ağrı değişimi olan dizler.",
         f"- r_CNN = **{prim['r_a']:.3f}**, r_geleneksel = **{prim['r_b']:.3f}**, aynı dizlerde r_uzman = "
         f"{assoc(both.d_exp, both.dpain):.3f}.",
         f"- Fark **{prim['diff']:+.3f}**, %95 GA [{prim['lo']:+.3f}, {prim['hi']:+.3f}] (hasta düzeyinde bootstrap, 2000 tekrar).",
         f"- **Yorum: {verdict}**\n",
         "## İkincil sonuçlar (tanımlayıcı)\n",
         f"- CNN ile uzman (val + test, {vs_exp['n']} diz): r_CNN − r_uzman = {vs_exp['diff']:+.3f} "
         f"[{vs_exp['lo']:+.3f}, {vs_exp['hi']:+.3f}].\n",
         "| Küme | Yöntem | Diz | r |", "|---|---|---|---|"]
    for name, g in (("val + test", main_set), ("train", train)):
        for col, lab in METHODS:
            gg = g.dropna(subset=[col, "dpain"])
            L.append(f"| {name} | {lab} | {len(gg)} | {assoc(gg[col], gg.dpain):.3f} |")
    L += ["", "### Kişi içi karşılaştırma (iki dizi de kümede olan hastalar; sağ − sol farkları)\n",
          "| Küme | Yöntem | Hasta | r |", "|---|---|---|---|"]
    for name, g in (("val + test", main_set), ("train", train)):
        for col, lab in METHODS:
            wp = within_person(g, col, "dpain")
            L.append(f"| {name} | {lab} | {wp['n_patients']} | {wp['r']:.3f} |")
    L += ["", "### İlerleyen ve ilerlemeyen dizlerde ortalama ΔAğrı (val + test; her yöntemin kendi Δ ≤ −0,7 mm tanımı)\n",
          "| Yöntem | İlerleyen diz | Ort. ΔAğrı | İlerlemeyen diz | Ort. ΔAğrı |", "|---|---|---|---|---|"]
    for col, lab in METHODS:
        g = main_set.dropna(subset=[col, "dpain"])
        prog = g[col] <= EVENT_MM
        L.append(f"| {lab} | {int(prog.sum())} | {g.dpain[prog].mean():+.2f} | {int((~prog).sum())} | {g.dpain[~prog].mean():+.2f} |")
    L += ["", "## Sınırlılıklar\n",
          "- Röntgen ile ağrı arasındaki ilişki literatürde zayıf; ağrıyı eklem aralığı dışındaki pek çok etken belirler.",
          "- WOMAC ağrısı tek bir ziyaretteki öz bildirime dayanır; günden güne değişebilir.",
          "- Değişim yalnızca medial en dar noktada; lateral daralma ve diğer bulgular (osteofit, kemik iliği lezyonu) yok.",
          "- Val ve test dizleri daha önce takip ve güvensizlik deneylerinde kullanıldı; burada yeni bir soru soruldu.\n"]
    with open(os.path.join(ROOT, "reports/agri_baglanti.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("primary:", prim)
    print("verdict:", verdict)


if __name__ == "__main__":
    main()
