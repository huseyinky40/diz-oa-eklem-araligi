# Nihai Rapor — OAI Baseline Diz Röntgeni Veri Setinin Elde Edilmesi

_`scripts/07_final_report.py` ile 2026-10-24 17:20 tarihinde gerçek çıktılardan üretildi. Ayrıntılı tablolar: `reports/data_quality_report.md`._

## 1. Hangi yöntemle veri elde edildi?

NIH NDA'daki `OAIBaselineImages` paketinin (kişisel ID 1251006) içinde bulunan `image03.txt` görüntü kayıt tablosu indirildi (91 MB). Bu tabloda 93.091 baseline görüntü arşivinin her biri için modalite, çekim açıklaması, hasta kimliği ve accession numarası bulunuyor. `image_modality = X-Ray` ve `image_description = Bilateral PA Fixed Flexion Knee` koşuluyla diz röntgenleri seçildi, S3 yolları paket manifestiyle eşleştirildi ve yalnızca bu arşivler resmî `downloadcmd -dp 1251006 -t <link listesi>` komutuyla indirildi. NDA web arayüzündeki (OPTION FOUR) filtreleme sorunu bu yolla tamamen atlandı.

## 2. Kapsamlı yöntem başarılı oldu mu? 727 görüntülük yönteme dönüldü mü?

**Evet, başarılı oldu.** Baseline'daki bilateral PA diz röntgenlerinin tamamı (4794 arşiv) bulundu. 727'lik alternatife dönülmedi; o alt kümenin 727 arşivinin hepsi bu kümenin içinde ve indirildi.

Önceki 727'lik denemede eşleşmeyen `0.E.1/<hasta_no>/<tarih>/<goruntu_no>` yolu NDA'da hiç yok. Aynı hastanın aynı tarihli bilateral PA röntgeni NDA'da `0.E.1/<hasta_no>/<tarih>/<goruntu_no>` olarak bulunuyor ve KL okuyucularının kullandığı barcode (<barcode>) bu görüntüye ait. Yani bu görüntü bir ikame değil, kendi barcode eşleşmesiyle kümede yer alıyor.

## 3. Sayılarla sonuç

| Soru | Sonuç |
|---|---|
| İndirilen arşiv | **4794 / 4794** |
| Toplam indirilen veri | **47.15 GB** |
| Doğrulanmış görüntü (gzip/tar sağlam, tek DICOM, başlık bilgileri image03 ile aynı, piksel verisi okunuyor) | **4794** |
| Benzersiz hasta | **4794** |
| Sağ diz / sol diz | **4794 / 4794** (her bilateral görüntüden 2 diz) |
| KL etiketi olan diz | **8953 / 9588** (%93.4); KL etiketli en az bir dizi olan görüntü: 4506 |
| JSN etiketi (OARSI medial / lateral) olan diz | **8953 / 8953** |
| Medial minimum JSW (mm) ölçümü olan diz | **6187** (ölçülemedi bayrağı olmayan: 6180) |
| Sabit konumlu medial JSW profili (x=0,150–0,300) | 6132 diz |
| Femorotibial açı (FTA) | 6149 diz |
| Fraktal trabeküler doku ölçümü | 579 diz |

**KL dağılımı (diz):** KL0: 3448, KL1: 1597, KL2: 2374, KL3: 1239, KL4: 295, eksik: 635

**Medial JSN (OARSI 0–3):** 0: 5806, 1: 1946, 2: 998, 3: 203  
**Lateral JSN (OARSI 0–3):** 0: 8222, 1: 373, 2: 264, 3: 94

JSW ölçümü daha az dizde var, çünkü OAI'nin JSW okuma projesi (readprj 16) yalnızca bir alt kümeyi ölçmüş: 6245 diz (3469 görüntü). Bu ölçümlerin barcode'larının hepsi görüntülerle eşleşti; eksik JSW bir eşleştirme kaybı değil, ölçümü yapılmamış dizlerdir.

## 4. Eşleştirme nasıl doğrulandı?

- **Hasta:** DICOM `PatientID` = image03 `src_subject_id` = klinik tablolardaki `src_subject_id` (OAI kimliği). NDA GUID (`subjectkey`) de tabloda tutuluyor; eşleştirme OAI kimliği ve barcode ile yapıldı.
- **Görüntü ↔ etiket:** KL/JSN/JSW tablolarındaki `barcode` ("Barcode of image analyzed") = image03 `accession_number` = DICOM `AccessionNumber`. Barcode'u görüntüyle uyuşmayan okuma etiket olarak kullanılmadı.
- **Diz tarafı:** `side` 1 = sağ, 2 = sol (NDA resmî veri sözlüğü).
- **Bilateral görüntüde yer:** R/L kurşun işaretleri 42 görüntülük örneklemde kontrol edildi: {'left': 40, 'not_visible': 1, 'left_partial': 1}. Ters yönde örnek bulunmadı. Hastanın sağ dizi görüntünün sol yarısında kabul edildi (`image_half`). Bu bir örneklem kontrolüdür.
- **Okuma projesi:** KL/OARSI için `readprj` 15 (yoksa 37), JSW için 16, FTA için 17 kullanıldı. Tekrar-okuma çalışmaları (19A/19B, 20A–D) kullanılmadı.

## 5. Kullanılabilir klinik özellikler (V00)

| Özellik | Kaynak | Düzey | Eksik % |
|---|---|---|---|
| `race` | oai_enrollee01 | hasta | 0.0 |
| `ethnicity` | oai_enrollee01 | hasta | 0.0 |
| `site` | oai_enrollee01 | hasta | 0.0 |
| `e_cohort` | oai_enrollee01 | hasta | 0.0 |
| `bmi` | oai_oarisk01 | hasta | 0.1 |
| `height_av` | oai_oarisk01 | hasta | 1.8 |
| `weight_met` | oai_oarisk01 | hasta | 0.1 |
| `famhxkr` | oai_oarisk01 | hasta | 1.0 |
| `koos_qol` | oai_koos_womac01 | hasta | 0.0 |
| `physical` | oai_sf1201 | hasta | 1.3 |
| `mental` | oai_sf1201 | hasta | 1.3 |
| `pase` | oai_pase01 | hasta | 0.6 |
| `cesd` | oai_ces_d01 | hasta | 1.4 |
| `w20mpace` | oai_physfunct01 | hasta | 0.4 |
| `w400mtim` | oai_physfunct01 | hasta | 4.8 |
| `cspace` | oai_physfunct01 | hasta | 5.0 |
| `womac_pain` | oai_koos_womac01 | diz | 0.0 |
| `womac_stiffness` | oai_koos_womac01 | diz | 0.1 |
| `womac_disability` | oai_koos_womac01 | diz | 0.4 |
| `womac_total` | oai_koos_womac01 | diz | 0.5 |
| `koos_pain` | oai_koos_womac01 | diz | 0.1 |
| `koos_symptoms` | oai_koos_womac01 | diz | 0.0 |
| `knee_surgery_ever` | oai_oarisk01 | diz | 0.2 |

Ayrıca: cinsiyet, X-ray anındaki yaş, görüntü tarihi ile V00 vizit tarihi farkı. Eksik değerler doldurulmadı; NDA sözlüğünde tanımlı eksik değer kodları sütun bazında eksik değere (NaN) çevrildi. OARSI skorları, JSW ve FTA, aynı röntgenin uzman okumalarıdır; KL tahmin deneylerinde giriş olarak kullanılmamalıdır.

## 6. Eşleşmeyen veya eksik kayıtlar

| Neden | Kayıt |
|---|---|
| verified image, no KL reading for this knee | 635 |

- **Okuması olmayan görüntüler:** V00'daki 4794 bilateral PA röntgeninden 4506'sının KL okuması var; kalan 288 görüntünün klinik pakette KL/OARSI okuması bulunmuyor. Bu görüntüler veri setinde tutuluyor, ancak etiketleri boş bırakıldı.
- **Bozuk veya eksik dosya:** bozuk arşiv 0, okunamayan DICOM 0, başlık uyuşmazlığı 0, eksik 0, yarım 0.
- **Boyutu "1" görünen arşivler:** NDA manifestinde 124 arşivin boyutu `1` görünüyor; hepsi gerçek boyutlu indi ve doğrulamayı geçti (124 tanesi `ok`).

## 7. Makine öğrenmesine hazır olma durumu

| Bölüm | Hasta | Diz | KL etiketli diz |
|---|---|---|---|
| test | 719 | 1438 | 1342 |
| train | 3355 | 6710 | 6267 |
| val | 720 | 1440 | 1344 |

- Bölme hasta düzeyinde yapıldı; bir hastanın bulunduğu en fazla bölüm sayısı = 1 (sızıntı yok).
- **Hazır:** görüntü–hasta–ziyaret tablosu, diz düzeyinde KL/JSN/osteofit/JSW tablosu, klinik özelliklerle birleşik ML tablosu, özellik sözlüğü, sabit bölüm, DICOM dosyaları.
- **Henüz yapılmadı:** diz bölgesinin kırpılması (ROI), görüntü ön işleme ve model eğitimi. Bu adımlar sonraki aşamada, makaledeki geleneksel yöntem ve önerilecek yeni yöntem için ortak olacak.

## 8. Dosyalar nerede?

| İçerik | Konum |
|---|---|
| Orijinal klinik veriler | `data/raw/OAIKneeClinical2026/` |
| NDA görüntü kayıt tablosu (image03) | `data/raw/nda_package_1251006_metadata/image03.txt` |
| NDA veri sözlükleri | `data/raw/nda_data_dictionaries/` |
| Orijinal X-ray arşivleri (.tar.gz) | `data/raw/nda_xray_archives/image03/00m/` |
| Çıkarılmış DICOM görüntüleri | `data/interim/xray_dicom_v00/<OAI_ID>_<accession>.dcm` |
| İndirme manifesti ve S3 link listeleri | `data/manifests/baseline_bpa_knee_manifest.csv`, `links_*.txt` |
| Arşiv doğrulama sonuçları | `data/manifests/xray_archive_verification.csv` |
| Görüntü–hasta–ziyaret tablosu | `data/processed/images_v00.csv` |
| Görüntü–KL/JSN/JSW tablosu | `data/processed/knee_labels_v00.csv` |
| ML tablosu (etiket + klinik + bölüm) | `data/processed/knees_v00_ml.csv` |
| Özellik sözlüğü / bölüm | `data/processed/feature_dictionary.csv`, `splits_v00.csv` |
| Eşleşmeyen kayıtlar | `reports/unmatched_records.csv` |
| Veri kalitesi raporu | `reports/data_quality_report.md` |
| Sağ/sol işaret kontrolü | `reports/side_qc/` |
| Betikler / talimatlar | `scripts/00–07`, `README.md` |
| İndirme ve doğrulama logları | `logs/` |
