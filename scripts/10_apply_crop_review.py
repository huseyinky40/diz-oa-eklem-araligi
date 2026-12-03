"""Merge the visual crop review into the crop table and write the crop QC summary (Turkish).

Usage: .venv/bin/python scripts/10_apply_crop_review.py [--visit V00|V01|V06]   (V06 / V01 use the _v06 / _v01 paths)
Inputs:  data/processed/knee_crops_v00.csv, reports/crop_qc/*/review.csv
Outputs: data/processed/knee_crops_v00.csv gains
           crop_review  : ok / wrong / not_reviewed
           crop_usable  : False only for crops reviewed as wrong
         reports/crop_qc/crop_qc_summary.md
"""
import argparse
import glob
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.visits import visit_paths  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--visit", choices=["V00", "V01", "V06"], default="V00")
    a = ap.parse_args()
    paths = visit_paths(a.visit)
    TABLE, qc = paths["crop_table"], paths["crop_qc"]
    t = pd.read_csv(TABLE, dtype={"accession_number": str})
    t["auto_flags"] = t.auto_flags.fillna("")
    reviews = {os.path.basename(os.path.dirname(p)): pd.read_csv(p)
               for p in sorted(glob.glob(os.path.join(qc, "*/review.csv")))}
    allr = pd.concat(reviews.values()).drop_duplicates("knee_id", keep="last")
    verdict = allr.set_index("knee_id").crop_ok.map({1: "ok", 0: "wrong"})
    t["crop_review"] = t.knee_id.map(verdict).fillna("not_reviewed")
    t["crop_usable"] = t.crop_review != "wrong"
    t.to_csv(TABLE, index=False)

    ml = pd.read_csv(os.path.join(ROOT, "data/processed/knees_v00_ml.csv"))
    m = t.merge(ml[["knee_id", "xrkl", "split"]], on="knee_id", how="left")
    rnd = reviews.get("random")
    n_rnd, k_rnd = (len(rnd), int((rnd.crop_ok == 0).sum())) if rnd is not None else (0, 0)
    upper = 1 - 0.025 ** (1 / n_rnd) if n_rnd and k_rnd == 0 else float("nan")
    flg = reviews.get("flagged")
    wrong = m[m.crop_review == "wrong"]

    L = ["# Diz kırpma kalite kontrolü" + {"V06": " — 4. yıl (V06)", "V01": " — 12. ay (V01)"}.get(a.visit, "") + "\n",
         "_`scripts/10_apply_crop_review.py` ile gerçek dosyalardan üretildi._\n",
         "## Yöntem\n",
         "- `scripts/08_crop_knees.py`: Her bilateral röntgenin sol yarısı hastanın sağ dizi, sağ yarısı sol dizi kabul edildi.",
         "  Eklem çizgisi, femur kondilinin alt kenarı (parlak→karanlık) ile hemen 2–6 mm altındaki tibia platosunun üst kenarının",
         "  (karanlık→parlak) oluşturduğu yatay kenar çiftiyle bulundu. Eğitim veya etiket kullanılmadı.",
         "- Görüntü kenarında bulunup üstü veya altı dokusuz olan adaylar ışınlama sınırı artefaktı sayıldı ve arama tekrarlandı.",
         f"- Kırpma: eklem merkezinde 140 × 140 mm, 1000 × 1000 piksel (0,14 mm/piksel), 16 bit PNG.\n",
         "## Otomatik işaretler\n",
         "| İşaret | Diz |", "|---|---|"]
    for k, v in t.auto_flags.str.split(";").explode().replace("", "(işaret yok)").value_counts().items():
        L.append(f"| {k} | {v} |")
    L += ["", "## Görsel kontrol\n",
          "| Grup | İncelenen | Doğru | Hatalı |", "|---|---|---|---|"]
    names = {"random": "İşaretsiz dizlerden rastgele örneklem", "flagged": "Otomatik işaretli dizlerin tamamı",
             "extra": "Önceki sürüme göre konumu değişen dizler"}
    for name, r in reviews.items():
        L.append(f"| {names.get(name, name)} | {len(r)} | {int((r.crop_ok == 1).sum())} | {int((r.crop_ok == 0).sum())} |")
    L += ["",
          f"- İşaretsiz dizlerde hata oranı: rastgele örneklemde {k_rnd}/{n_rnd}. "
          + (f"Gerçek hata oranı %95 güvenle en fazla %{100 * upper:.1f} (Clopper–Pearson üst sınırı)." if upper == upper else ""),
          f"- Hatalı bulunan kırpıntı: **{len(wrong)}** diz; bunların {int(wrong.xrkl.notna().sum())} tanesinin KL notu var "
          f"(bölümlere göre: {wrong[wrong.xrkl.notna()].split.value_counts().to_dict()}). Bu dizler `crop_usable = False` ile işaretlendi ve deneylerden çıkarılacak.",
          "- Hata türleri: ışınlama sınırı veya görüntünün dışına taşan bölge, metal plak/vida, dizin kırpıntının dışına kayması.",
          f"- Kontrol, 320 piksellik küçük önizlemeler üzerinde görsel olarak yapıldı. Kararlar `{os.path.relpath(qc, ROOT)}/*/review.csv` dosyalarında.\n",
          "## Kullanılabilir kırpıntılar\n",
          f"- Toplam diz: {len(t)}; kullanılabilir: **{int(t.crop_usable.sum())}**",
          f"- KL notu olan ve kırpıntısı kullanılabilir diz: **{int((m.crop_usable & m.xrkl.notna()).sum())}** "
          f"(eğitim {int((m.crop_usable & m.xrkl.notna() & (m.split == 'train')).sum())}, "
          f"doğrulama {int((m.crop_usable & m.xrkl.notna() & (m.split == 'val')).sum())}, "
          f"test {int((m.crop_usable & m.xrkl.notna() & (m.split == 'test')).sum())})"]
    with open(os.path.join(qc, "crop_qc_summary.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print(t.crop_review.value_counts().to_string())
    print("usable with KL:", int((m.crop_usable & m.xrkl.notna()).sum()))


if __name__ == "__main__":
    main()
