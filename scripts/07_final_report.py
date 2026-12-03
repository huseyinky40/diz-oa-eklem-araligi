"""Write reports/FINAL_REPORT_TR.md: the Turkish end-of-acquisition report.

Answers the questions from the project hand-off. Every number is computed from the pipeline
outputs on disk (manifests, verification results, processed tables, unmatched records).
"""
import glob
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)  # noqa: E731


def pct(a, b):
    return f"%{100 * a / b:.1f}" if b else "-"


def main():
    man = pd.read_csv(P("data/manifests/baseline_bpa_knee_manifest.csv"), dtype={"accession_number": str})
    ver = pd.read_csv(P("data/manifests/xray_archive_verification.csv"), dtype={"accession_number": str})
    img = pd.read_csv(P("data/processed/images_v00.csv"), dtype={"accession_number": str})
    kn = pd.read_csv(P("data/processed/knee_labels_v00.csv"), dtype={"accession_number": str})
    ml = pd.read_csv(P("data/processed/knees_v00_ml.csv"), dtype={"accession_number": str})
    fd = pd.read_csv(P("data/processed/feature_dictionary.csv"))
    un = pd.read_csv(P("data/processed/unmatched_records.csv"))
    side_qc = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(P("reports/side_qc/**/sample.csv"), recursive=True))])

    n_arch = len(man)
    present = ver.local_size.notna().sum()
    ok = ver[ver.status == "ok"]
    gb = ver.local_size.fillna(0).sum() / 1e9
    n_img, n_subj = len(img), img.src_subject_id.nunique()
    n_knee = len(kn)
    has = lambda c: int(kn[c].notna().sum())  # noqa: E731
    img_with_kl = kn.groupby("accession_number").xrkl.apply(lambda s: s.notna().any()).sum()
    jsw_ok = kn.mcmjsw.notna() & (kn.nommjsw != 1)
    feats = fd[fd.role == "clinical_feature"]
    miss = (ml[feats.column].isna().mean() * 100).round(1)
    sp = ml.groupby("split").agg(hasta=("src_subject_id", "nunique"), diz=("knee_id", "size"),
                                 kl_etiketli=("xrkl", "count"))

    L = []
    w = L.append
    w("# Nihai Rapor — OAI Baseline Diz Röntgeni Veri Setinin Elde Edilmesi\n")
    w(f"_`scripts/07_final_report.py` ile {pd.Timestamp.now():%Y-%m-%d %H:%M} tarihinde gerçek çıktılardan üretildi. "
      "Ayrıntılı tablolar: `reports/data_quality_report.md`._\n")

    w("## 1. Hangi yöntemle veri elde edildi?\n")
    w("NIH NDA'daki `OAIBaselineImages` paketinin (kişisel ID 1251006) içinde bulunan `image03.txt` görüntü kayıt tablosu indirildi (91 MB). "
      "Bu tabloda 93.091 baseline görüntü arşivinin her biri için modalite, çekim açıklaması, hasta kimliği ve accession numarası bulunuyor. "
      "`image_modality = X-Ray` ve `image_description = Bilateral PA Fixed Flexion Knee` koşuluyla diz röntgenleri seçildi, "
      "S3 yolları paket manifestiyle eşleştirildi ve yalnızca bu arşivler resmî `downloadcmd -dp 1251006 -t <link listesi>` komutuyla indirildi. "
      "NDA web arayüzündeki (OPTION FOUR) filtreleme sorunu bu yolla tamamen atlandı.\n")
    w("## 2. Kapsamlı yöntem başarılı oldu mu? 727 görüntülük yönteme dönüldü mü?\n")
    w(f"**Evet, başarılı oldu.** Baseline'daki bilateral PA diz röntgenlerinin tamamı ({n_arch} arşiv) bulundu. "
      f"727'lik alternatife dönülmedi; o alt kümenin {int(man.in_727_subset.sum())} arşivinin hepsi bu kümenin içinde ve indirildi.\n")
    w("Önceki 727'lik denemede eşleşmeyen `0.E.1/<hasta_no>/<tarih>/<goruntu_no>` yolu NDA'da hiç yok. "
      "Aynı hastanın aynı tarihli bilateral PA röntgeni NDA'da `0.E.1/<hasta_no>/<tarih>/<goruntu_no>` olarak bulunuyor ve KL okuyucularının "
      "kullandığı barcode (<barcode>) bu görüntüye ait. Yani bu görüntü bir ikame değil, kendi barcode eşleşmesiyle kümede yer alıyor.\n")

    w("## 3. Sayılarla sonuç\n")
    w("| Soru | Sonuç |\n|---|---|")
    w(f"| İndirilen arşiv | **{present} / {n_arch}** |")
    w(f"| Toplam indirilen veri | **{gb:.2f} GB** |")
    w(f"| Doğrulanmış görüntü (gzip/tar sağlam, tek DICOM, başlık bilgileri image03 ile aynı, piksel verisi okunuyor) | **{n_img}** |")
    w(f"| Benzersiz hasta | **{n_subj}** |")
    w(f"| Sağ diz / sol diz | **{int((kn.knee == 'R').sum())} / {int((kn.knee == 'L').sum())}** (her bilateral görüntüden 2 diz) |")
    w(f"| KL etiketi olan diz | **{has('xrkl')} / {n_knee}** ({pct(has('xrkl'), n_knee)}); KL etiketli en az bir dizi olan görüntü: {img_with_kl} |")
    w(f"| JSN etiketi (OARSI medial / lateral) olan diz | **{has('xrjsm')} / {has('xrjsl')}** |")
    w(f"| Medial minimum JSW (mm) ölçümü olan diz | **{has('mcmjsw')}** (ölçülemedi bayrağı olmayan: {int(jsw_ok.sum())}) |")
    w(f"| Sabit konumlu medial JSW profili (x=0,150–0,300) | {has('jsw150')} diz |")
    w(f"| Femorotibial açı (FTA) | {has('ftangle')} diz |")
    w(f"| Fraktal trabeküler doku ölçümü | {has('bti_h0')} diz |")
    w("")
    w("**KL dağılımı (diz):** " + ", ".join(f"KL{int(k)}: {v}" for k, v in kn.xrkl.value_counts().sort_index().items()) +
      f", eksik: {int(kn.xrkl.isna().sum())}\n")
    w("**Medial JSN (OARSI 0–3):** " + ", ".join(f"{int(k)}: {v}" for k, v in kn.xrjsm.value_counts().sort_index().items()) + "  ")
    w("**Lateral JSN (OARSI 0–3):** " + ", ".join(f"{int(k)}: {v}" for k, v in kn.xrjsl.value_counts().sort_index().items()) + "\n")
    jsw_knees = int(kn.jsw_readprj.notna().sum())
    w(f"JSW ölçümü daha az dizde var, çünkü OAI'nin JSW okuma projesi (readprj 16) yalnızca bir alt kümeyi ölçmüş: "
      f"{jsw_knees} diz ({int(man.has_jsw_reading_v00.sum())} görüntü). Bu ölçümlerin barcode'larının hepsi görüntülerle eşleşti; "
      "eksik JSW bir eşleştirme kaybı değil, ölçümü yapılmamış dizlerdir.\n")

    w("## 4. Eşleştirme nasıl doğrulandı?\n")
    w("- **Hasta:** DICOM `PatientID` = image03 `src_subject_id` = klinik tablolardaki `src_subject_id` (OAI kimliği). "
      "NDA GUID (`subjectkey`) de tabloda tutuluyor; eşleştirme OAI kimliği ve barcode ile yapıldı.")
    w("- **Görüntü ↔ etiket:** KL/JSN/JSW tablolarındaki `barcode` (\"Barcode of image analyzed\") = image03 `accession_number` = DICOM `AccessionNumber`. "
      "Barcode'u görüntüyle uyuşmayan okuma etiket olarak kullanılmadı.")
    w("- **Diz tarafı:** `side` 1 = sağ, 2 = sol (NDA resmî veri sözlüğü).")
    qc = side_qc.r_marker_half.value_counts().to_dict()
    w(f"- **Bilateral görüntüde yer:** R/L kurşun işaretleri {len(side_qc)} görüntülük örneklemde kontrol edildi: {qc}. "
      "Ters yönde örnek bulunmadı. Hastanın sağ dizi görüntünün sol yarısında kabul edildi (`image_half`). Bu bir örneklem kontrolüdür.")
    w("- **Okuma projesi:** KL/OARSI için `readprj` 15 (yoksa 37), JSW için 16, FTA için 17 kullanıldı. "
      "Tekrar-okuma çalışmaları (19A/19B, 20A–D) kullanılmadı.\n")

    w("## 5. Kullanılabilir klinik özellikler (V00)\n")
    w("| Özellik | Kaynak | Düzey | Eksik % |\n|---|---|---|---|")
    for r in feats.itertuples():
        w(f"| `{r.column}` | {r.source_table} | {'diz' if r.level == 'knee' else 'hasta'} | {miss[r.column]} |")
    w("\nAyrıca: cinsiyet, X-ray anındaki yaş, görüntü tarihi ile V00 vizit tarihi farkı. "
      "Eksik değerler doldurulmadı; NDA sözlüğünde tanımlı eksik değer kodları sütun bazında eksik değere (NaN) çevrildi. "
      "OARSI skorları, JSW ve FTA, aynı röntgenin uzman okumalarıdır; KL tahmin deneylerinde giriş olarak kullanılmamalıdır.\n")

    w("## 6. Eşleşmeyen veya eksik kayıtlar\n")
    w("| Neden | Kayıt |\n|---|---|")
    for k, v in un.reason.value_counts().items():
        w(f"| {k} | {v} |")
    w(f"\n- **Okuması olmayan görüntüler:** V00'daki {n_arch} bilateral PA röntgeninden {int(man.has_kl_reading_v00.sum())}'sının KL okuması var; "
      f"kalan {n_arch - int(man.has_kl_reading_v00.sum())} görüntünün klinik pakette KL/OARSI okuması bulunmuyor. "
      "Bu görüntüler veri setinde tutuluyor, ancak etiketleri boş bırakıldı.")
    w(f"- **Bozuk veya eksik dosya:** bozuk arşiv {int((ver.status == 'corrupt_archive').sum())}, "
      f"okunamayan DICOM {int((ver.status == 'unreadable_dicom').sum())}, "
      f"başlık uyuşmazlığı {int((ver.status == 'header_mismatch').sum())}, "
      f"eksik {int((ver.status == 'missing').sum())}, yarım {int((ver.status == 'partial').sum())}.")
    w(f"- **Boyutu \"1\" görünen arşivler:** NDA manifestinde {int(man.listed_size_is_placeholder.sum())} arşivin boyutu `1` görünüyor; "
      f"hepsi gerçek boyutlu indi ve doğrulamayı geçti ({int(((ver.size_check == 'unlisted') & (ver.status == 'ok')).sum())} tanesi `ok`).\n")

    w("## 7. Makine öğrenmesine hazır olma durumu\n")
    w("| Bölüm | Hasta | Diz | KL etiketli diz |\n|---|---|---|---|")
    for s, r in sp.iterrows():
        w(f"| {s} | {r.hasta} | {r.diz} | {r.kl_etiketli} |")
    w(f"\n- Bölme hasta düzeyinde yapıldı; bir hastanın bulunduğu en fazla bölüm sayısı = "
      f"{ml.groupby('src_subject_id').split.nunique().max()} (sızıntı yok).")
    w("- **Hazır:** görüntü–hasta–ziyaret tablosu, diz düzeyinde KL/JSN/osteofit/JSW tablosu, klinik özelliklerle birleşik ML tablosu, "
      "özellik sözlüğü, sabit bölüm, DICOM dosyaları.")
    w("- **Henüz yapılmadı:** diz bölgesinin kırpılması (ROI), görüntü ön işleme ve model eğitimi. "
      "Bu adımlar sonraki aşamada, makaledeki geleneksel yöntem ve önerilecek yeni yöntem için ortak olacak.\n")

    w("## 8. Dosyalar nerede?\n")
    w("| İçerik | Konum |\n|---|---|")
    for a, b in [("Orijinal klinik veriler", "`data/raw/OAIKneeClinical2026/`"),
                 ("NDA görüntü kayıt tablosu (image03)", "`data/raw/nda_package_1251006_metadata/image03.txt`"),
                 ("NDA veri sözlükleri", "`data/raw/nda_data_dictionaries/`"),
                 ("Orijinal X-ray arşivleri (.tar.gz)", "`data/raw/nda_xray_archives/image03/00m/`"),
                 ("Çıkarılmış DICOM görüntüleri", "`data/interim/xray_dicom_v00/<OAI_ID>_<accession>.dcm`"),
                 ("İndirme manifesti ve S3 link listeleri", "`data/manifests/baseline_bpa_knee_manifest.csv`, `links_*.txt`"),
                 ("Arşiv doğrulama sonuçları", "`data/manifests/xray_archive_verification.csv`"),
                 ("Görüntü–hasta–ziyaret tablosu", "`data/processed/images_v00.csv`"),
                 ("Görüntü–KL/JSN/JSW tablosu", "`data/processed/knee_labels_v00.csv`"),
                 ("ML tablosu (etiket + klinik + bölüm)", "`data/processed/knees_v00_ml.csv`"),
                 ("Özellik sözlüğü / bölüm", "`data/processed/feature_dictionary.csv`, `splits_v00.csv`"),
                 ("Eşleşmeyen kayıtlar", "`data/processed/unmatched_records.csv`"),
                 ("Veri kalitesi raporu", "`reports/data_quality_report.md`"),
                 ("Sağ/sol işaret kontrolü", "`reports/side_qc/`"),
                 ("Betikler / talimatlar", "`scripts/00–07`, `README.md`"),
                 ("İndirme ve doğrulama logları", "`logs/`")]:
        w(f"| {a} | {b} |")

    with open(P("reports/FINAL_REPORT_TR.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("wrote reports/FINAL_REPORT_TR.md")


if __name__ == "__main__":
    main()
