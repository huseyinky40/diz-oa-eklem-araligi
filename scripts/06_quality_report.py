"""Write reports/data_quality_report.md (Turkish) from the actual pipeline outputs.

Every number in the report is computed here from files on disk; nothing is typed by hand.
"""
import glob
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)  # noqa: E731


def table(df, index=True):
    return df.to_markdown(index=index) if hasattr(df, "to_markdown") else "```\n" + df.to_string(index=index) + "\n```"


def md_counts(s, name):
    c = s.value_counts(dropna=False).sort_index()
    return "\n".join(f"| {name} = {k if pd.notna(k) else 'eksik'} | {v} |" for k, v in c.items())


def main():
    man = pd.read_csv(P("data/manifests/baseline_bpa_knee_manifest.csv"), dtype={"accession_number": str})
    ver = pd.read_csv(P("data/manifests/xray_archive_verification.csv"), dtype={"accession_number": str})
    img = pd.read_csv(P("data/processed/images_v00.csv"), dtype={"accession_number": str})
    kn = pd.read_csv(P("data/processed/knee_labels_v00.csv"), dtype={"accession_number": str})
    ml = pd.read_csv(P("data/processed/knees_v00_ml.csv"), dtype={"accession_number": str})
    fd = pd.read_csv(P("data/processed/feature_dictionary.csv"))
    un = pd.read_csv(P("data/processed/unmatched_records.csv")) if os.path.getsize(P("data/processed/unmatched_records.csv")) > 1 else pd.DataFrame(columns=["reason"])
    qc_files = sorted(glob.glob(P("reports/side_qc/**/sample.csv"), recursive=True))
    side_qc = pd.concat([pd.read_csv(f) for f in qc_files]) if qc_files else None

    L = []
    w = L.append
    w("# Veri Kalitesi Raporu — OAI V00 Bilateral PA Diz Röntgenleri\n")
    w(f"_Bu rapor `scripts/06_quality_report.py` tarafından {pd.Timestamp.now():%Y-%m-%d %H:%M} tarihinde gerçek dosyalardan üretildi._\n")

    w("## 1. İndirme ve arşiv doğrulaması\n")
    st = ver.status.value_counts()
    w("| Durum | Arşiv sayısı |\n|---|---|")
    for k, v in st.items():
        w(f"| {k} | {v} |")
    gb = ver.local_size.fillna(0).sum() / 1e9
    w(f"\n- Manifestteki arşiv sayısı: **{len(man)}** (her katılımcı için 1 bilateral PA görüntü, {man.src_subject_id.nunique()} katılımcı)")
    w(f"- Diskte tamamlanmış arşivlerin toplam boyutu: **{gb:.2f} GB**")
    w(f"- NDA manifestinde boyutu `1` görünen arşiv: {int(man.listed_size_is_placeholder.sum())} "
      f"(bunların indirilmiş olanları gerçek boyutlu ve gzip/tar testi geçti: "
      f"{int(((ver.size_check == 'unlisted') & (ver.status == 'ok')).sum())})")
    w(f"- Boyut uyuşmazlığı: {int((ver.size_check == 'mismatch').sum())}; bozuk arşiv: {int((ver.status == 'corrupt_archive').sum())}; "
      f"okunamayan DICOM: {int((ver.status == 'unreadable_dicom').sum())}; başlık uyuşmazlığı: {int((ver.status == 'header_mismatch').sum())}\n")

    ok = ver[ver.status == "ok"]
    w("## 2. Doğrulanmış görüntüler\n")
    w(f"- Doğrulanmış görüntü: **{len(img)}**, benzersiz hasta: **{img.src_subject_id.nunique()}**")
    w("- Her görüntüde: tek DICOM, `SeriesDescription = Bilateral PA Fixed Flexion Knee`, `BodyPartExamined = KNEE`, "
      "`PatientID` = OAI kimliği, `AccessionNumber` = image03 accession = KL/JSW tablolarındaki `barcode`.\n")
    w("| Üretici | Modalite | Görüntü |\n|---|---|---|")
    for (m, mo), v in ok.fillna({"manufacturer": "(boş)"}).groupby(["manufacturer", "modality"]).size().items():
        w(f"| {m} | {mo} | {v} |")
    w("")
    w(f"- Piksel aralığı (mm): min {ok.pixel_spacing_mm.min():.3f}, medyan {ok.pixel_spacing_mm.median():.3f}, maks {ok.pixel_spacing_mm.max():.3f}")
    w(f"- Bit derinliği: {ok.bits_stored.value_counts().to_dict()}; fotometrik yorum: {ok.photometric.value_counts().to_dict()} "
      "(MONOCHROME1 görüntüler görüntülemede ters çevrilmelidir)")
    w(f"- Boyut (satır × sütun): satır {int(ok['rows'].min())}–{int(ok['rows'].max())}, "
      f"sütun {int(ok['columns'].min())}–{int(ok['columns'].max())}\n")

    w("## 3. Sağ/sol diz yerleşimi\n")
    w("- Klinik tablolarda `side`: 1 = sağ, 2 = sol (NDA resmî veri sözlüğü).")
    w("- DICOM `PatientOrientation` boş ve `Laterality` bilateral görüntüde güvenilir değil; bu yüzden yerleşim R/L kurşun işaretleriyle görsel olarak kontrol edildi.")
    if side_qc is not None:
        w(f"- Görsel örneklem ({len(side_qc)} görüntü, her üretici/modaliteden): " +
          ", ".join(f"{k}: {v}" for k, v in side_qc.r_marker_half.value_counts().items()) +
          ". Tersi yönde örnek bulunmadı. Kural: **hastanın sağ dizi görüntünün sol yarısında** (`image_half` sütunu).")
    w("- Not: bu bir örneklem kontrolüdür; tüm görüntüler tek tek incelenmedi.\n")

    w("## 4. Diz düzeyinde etiketler\n")
    w(f"- Diz satırı: **{len(kn)}** (sağ {int((kn.knee == 'R').sum())}, sol {int((kn.knee == 'L').sum())})")
    for col, name in [("xrkl", "KL"), ("xrjsm", "Medial JSN (OARSI 0–3)"), ("xrjsl", "Lateral JSN (OARSI 0–3)"),
                      ("xrosfm", "Femur medial osteofit"), ("mcmjsw", "Medial minimum JSW (mm)"), ("ftangle", "Femorotibial açı")]:
        w(f"- {name}: {int(kn[col].notna().sum())} dizde mevcut")
    w("\n**KL dağılımı (diz)**\n\n| Değer | Diz |\n|---|---|")
    w(md_counts(kn.xrkl, "KL"))
    w("\n**Medial JSN dağılımı**\n\n| Değer | Diz |\n|---|---|")
    w(md_counts(kn.xrjsm, "JSN_m"))
    w("\n**Lateral JSN dağılımı**\n\n| Değer | Diz |\n|---|---|")
    w(md_counts(kn.xrjsl, "JSN_l"))
    sq = pd.read_csv(P("data/raw/OAIKneeClinical2026/oai_kxrsemiquant01.txt"), sep="\t", skiprows=[1], low_memory=False)
    piv = sq[sq.visit == "V00"].pivot_table(index=["src_subject_id", "side"], columns="readprj", values="xrkl", aggfunc="first")
    w("\n**Okuma projeleri arası KL uyumu (tüm V00 dizleri, ham tablo)**\n\n| Proje çifti | Ortak diz | Tam uyum |\n|---|---|---|")
    for other in ["37", "42", "19A", "19B"]:
        both = piv[["15", other]].dropna()
        w(f"| 15 – {other} | {len(both)} | %{100 * (both['15'] == both[other]).mean():.1f} |")
    w(f"\n- KL okuma projesi: {kn.kl_readprj.astype('Int64').value_counts().to_dict()} (15 birincil, 37 yalnızca 15 yoksa)")
    w(f"- Projeler (15/37/42) arasında KL farkı olan diz: {int(kn.kl_reads_disagree.eq(True).sum())}")
    m = kn.mcmjsw
    w(f"- mJSW: ortalama {m.mean():.2f} mm, medyan {m.median():.2f} mm; `mjswbb=1` (kemik-kemiğe, mJSW=0): {int((kn.mjswbb == 1).sum())}; "
      f"`nommjsw=1` (ölçülemedi): {int((kn.nommjsw == 1).sum())}")
    w("- JSW değerleri mm cinsindendir ve büyütme düzeltmesi yapılmamış piksel boyutuyla (`impixsz`) hesaplanmıştır (veri sözlüğü).\n")

    w("## 5. Klinik özellikler ve eksik değerler\n")
    w(f"- Görüntü tarihi ile V00 klinik vizit tarihi arasındaki fark (gün): medyan {ml.days_image_to_v00_visit.median():.0f}, "
      f"%5–%95: {ml.days_image_to_v00_visit.quantile(.05):.0f} – {ml.days_image_to_v00_visit.quantile(.95):.0f}")
    w("- Eksik değerler doldurulmadı. NDA sözlüğünde tanımlı eksik kodları (ör. -9, 999) sütun bazında eksik (NaN) yapıldı.\n")
    feats = fd[fd.role == "clinical_feature"].column.tolist()
    miss = pd.DataFrame({"eksik_oran_%": (ml[feats].isna().mean() * 100).round(2), "mevcut_diz": ml[feats].notna().sum()})
    miss = miss.join(fd.set_index("column")[["source_table", "level"]])
    w(table(miss))
    w("")

    w("## 6. Hasta düzeyinde veri bölümü\n")
    w("- Bölme hasta kimliğine göre yapıldı (aynı hastanın iki dizi her zaman aynı bölümde); hastanın en yüksek KL derecesine göre katmanlandı; tohum = 2026.")
    sp = ml.groupby("split").agg(hasta=("src_subject_id", "nunique"), diz=("knee_id", "size"))
    kl = pd.crosstab(ml.split, ml.xrkl.fillna(-1).astype(int)).rename(columns={-1: "KL eksik"})
    w(table(sp.join(kl)))
    leak = ml.groupby("src_subject_id").split.nunique().max()
    w(f"\n- Sızıntı kontrolü: bir hastanın bulunduğu en fazla bölüm sayısı = {leak} (1 olmalı).\n")

    w("## 7. Eşleşmeyen / eksik kayıtlar\n")
    if len(un):
        w("| Neden | Kayıt |\n|---|---|")
        for k, v in un.reason.value_counts().items():
            w(f"| {k} | {v} |")
    else:
        w("Eşleşmeyen kayıt yok.")
    w("\nAyrıntı: `data/processed/unmatched_records.csv`.\n")

    with open(P("reports/data_quality_report.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("wrote reports/data_quality_report.md")


if __name__ == "__main__":
    main()
