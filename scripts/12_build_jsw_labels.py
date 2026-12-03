"""Part 1 labels: OAI baseline JSW (project 16) for every usable knee crop, plus the pixel-scale check.

Outputs: data/processed/jsw_labels_v00.csv, reports/part1_scale_check.md
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.jsw_labels import LATERAL, MEDIAL, TARGETS, build_jsw_labels, scale_check  # noqa: E402
from kneeoa.splits import load_splits  # noqa: E402


def main():
    lab = build_jsw_labels(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt"),
                           os.path.join(ROOT, "data/processed/knee_crops_v00.csv"), load_splits())
    lab.to_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"), index=False)
    sc = scale_check(lab)
    with open(os.path.join(ROOT, "data/raw/nda_data_dictionaries/oai_kxrquantjsw01.json")) as f:
        desc = {e["name"]: e.get("description", "") for e in json.load(f)["dataElements"]}

    L = ["# Parça 1 — Etiketler ve ölçek kontrolü\n", "_`scripts/12_build_jsw_labels.py` ile üretildi._\n"]
    if not 0.98 <= sc["median_ratio"] <= 1.02:
        L.append(f"**UYARI:** OAI `impixsz` / DICOM piksel aralığı medyan oranı {sc['median_ratio']:.3f}; "
                 "hedefler kırpıntı ölçeğine çevrildi (`scale_factor`).\n")
    L += ["## Ölçek kontrolü\n",
          f"- `impixsz / native_spacing_mm`: medyan **{sc['median_ratio']:.4f}**, %5–%95: {sc['p05']:.4f}–{sc['p95']:.4f} (n = {sc['n']})",
          f"- `impixsz` eksik olduğu için hedefleri maskelenen diz: {int(lab.impixsz.isna().sum())}",
          "- Kural: hedefler = ham OAI değeri × (`native_spacing_mm / impixsz`). Ham değerler `raw_*` sütunlarında.\n",
          "## Etiket sayıları (maske = 1)\n", "| Hedef | Toplam | Eğitim | Doğrulama | Test |", "|---|---|---|---|---|"]
    for t in TARGETS:
        m = lab[lab[f"mask_{t}"] == 1]
        c = m.split.value_counts()
        L.append(f"| `{t}` | {len(m)} | {c.get('train', 0)} | {c.get('val', 0)} | {c.get('test', 0)} |")
    L += ["", f"- Kemik kemiğe (`mjswbb = 1`, mJSW = 0 geçerli değer): {int((lab.mjswbb == 1).sum())} diz",
          f"- Ölçülemedi (`nommjsw = 1`, maskelendi): {int((lab.nommjsw == 1).sum())} diz",
          f"- Tam medial profil: {int(lab[[f'mask_{c}' for c in MEDIAL]].all(axis=1).sum())}; "
          f"tam lateral profil: {int(lab[[f'mask_{c}' for c in LATERAL]].all(axis=1).sum())}\n",
          "## JSW profil konumlarının tanımı (NDA veri sözlüğü)\n"]
    for c in ["cfwdth", "xmjsw", "jsw150", "jsw300", "ljsw700", "ljsw900", "impixsz"]:
        L.append(f"- `{c}`: {desc.get(c, '(sözlükte yok)')}")
    L += ["", "Sözlük, x = 1,0'ı femoral kondil genişliğiyle tanımlıyor; x = 0'ın hangi kenar olduğu sözlükte açıkça yazmıyor. "
          "Planın karşılaştırmaları yalnızca minimumlar ve doğrudan OAI hedefleri üzerinden yapıldığı için bu belirsizlik sonuçları etkilemez."]
    with open(os.path.join(ROOT, "reports/part1_scale_check.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print(json.dumps(sc), "rows:", len(lab), "mcmjsw labels:", int(lab.mask_mcmjsw.sum()))


if __name__ == "__main__":
    main()
