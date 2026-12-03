# Veri Kalitesi Raporu — OAI V00 Bilateral PA Diz Röntgenleri

_Bu rapor `scripts/06_quality_report.py` tarafından 2026-10-24 17:19 tarihinde gerçek dosyalardan üretildi._

## 1. İndirme ve arşiv doğrulaması

| Durum | Arşiv sayısı |
|---|---|
| ok | 4794 |

- Manifestteki arşiv sayısı: **4794** (her katılımcı için 1 bilateral PA görüntü, 4794 katılımcı)
- Diskte tamamlanmış arşivlerin toplam boyutu: **47.15 GB**
- NDA manifestinde boyutu `1` görünen arşiv: 124 (bunların indirilmiş olanları gerçek boyutlu ve gzip/tar testi geçti: 124)
- Boyut uyuşmazlığı: 0; bozuk arşiv: 0; okunamayan DICOM: 0; başlık uyuşmazlığı: 0

## 2. Doğrulanmış görüntüler

- Doğrulanmış görüntü: **4794**, benzersiz hasta: **4794**
- Her görüntüde: tek DICOM, `SeriesDescription = Bilateral PA Fixed Flexion Knee`, `BodyPartExamined = KNEE`, `PatientID` = OAI kimliği, `AccessionNumber` = image03 accession = KL/JSW tablolarındaki `barcode`.

| Üretici | Modalite | Görüntü |
|---|---|---|
| (boş) | RG | 397 |
| AGFA | CR | 1174 |
| Agfa-Gevaert AG | CR | 1306 |
| FUJI PHOTO FILM Co., ltd. | CR | 226 |
| LS100 | RG | 938 |
| Swissray | CR | 753 |

- Piksel aralığı (mm): min 0.100, medyan 0.150, maks 0.200
- Bit derinliği: {16.0: 4624, 12.0: 170}; fotometrik yorum: {'MONOCHROME2': 4731, 'MONOCHROME1': 63} (MONOCHROME1 görüntüler görüntülemede ters çevrilmelidir)
- Boyut (satır × sütun): satır 1596–4761, sütun 1680–4864

## 3. Sağ/sol diz yerleşimi

- Klinik tablolarda `side`: 1 = sağ, 2 = sol (NDA resmî veri sözlüğü).
- DICOM `PatientOrientation` boş ve `Laterality` bilateral görüntüde güvenilir değil; bu yüzden yerleşim R/L kurşun işaretleriyle görsel olarak kontrol edildi.
- Görsel örneklem (42 görüntü, her üretici/modaliteden): left: 40, not_visible: 1, left_partial: 1. Tersi yönde örnek bulunmadı. Kural: **hastanın sağ dizi görüntünün sol yarısında** (`image_half` sütunu).
- Not: bu bir örneklem kontrolüdür; tüm görüntüler tek tek incelenmedi.

## 4. Diz düzeyinde etiketler

- Diz satırı: **9588** (sağ 4794, sol 4794)
- KL: 8953 dizde mevcut
- Medial JSN (OARSI 0–3): 8953 dizde mevcut
- Lateral JSN (OARSI 0–3): 8953 dizde mevcut
- Femur medial osteofit: 5539 dizde mevcut
- Medial minimum JSW (mm): 6187 dizde mevcut
- Femorotibial açı: 6149 dizde mevcut

**KL dağılımı (diz)**

| Değer | Diz |
|---|---|
| KL = 0.0 | 3448 |
| KL = 1.0 | 1597 |
| KL = 2.0 | 2374 |
| KL = 3.0 | 1239 |
| KL = 4.0 | 295 |
| KL = eksik | 635 |

**Medial JSN dağılımı**

| Değer | Diz |
|---|---|
| JSN_m = 0.0 | 5806 |
| JSN_m = 1.0 | 1946 |
| JSN_m = 2.0 | 998 |
| JSN_m = 3.0 | 203 |
| JSN_m = eksik | 635 |

**Lateral JSN dağılımı**

| Değer | Diz |
|---|---|
| JSN_l = 0.0 | 8222 |
| JSN_l = 1.0 | 373 |
| JSN_l = 2.0 | 264 |
| JSN_l = 3.0 | 94 |
| JSN_l = eksik | 635 |

**Okuma projeleri arası KL uyumu (tüm V00 dizleri, ham tablo)**

| Proje çifti | Ortak diz | Tam uyum |
|---|---|---|
| 15 – 37 | 3316 | %98.9 |
| 15 – 42 | 482 | %96.5 |
| 15 – 19A | 298 | %100.0 |
| 15 – 19B | 298 | %66.1 |

- KL okuma projesi: {np.int64(15): 8921, np.int64(37): 32} (15 birincil, 37 yalnızca 15 yoksa)
- Projeler (15/37/42) arasında KL farkı olan diz: 54
- mJSW: ortalama 4.15 mm, medyan 4.24 mm; `mjswbb=1` (kemik-kemiğe, mJSW=0): 80; `nommjsw=1` (ölçülemedi): 22
- JSW değerleri mm cinsindendir ve büyütme düzeltmesi yapılmamış piksel boyutuyla (`impixsz`) hesaplanmıştır (veri sözlüğü).

## 5. Klinik özellikler ve eksik değerler

- Görüntü tarihi ile V00 klinik vizit tarihi arasındaki fark (gün): medyan 33, %5–%95: 12 – 55
- Eksik değerler doldurulmadı. NDA sözlüğünde tanımlı eksik kodları (ör. -9, 999) sütun bazında eksik (NaN) yapıldı.

|                   |   eksik_oran_% |   mevcut_diz | source_table     | level   |
|:------------------|---------------:|-------------:|:-----------------|:--------|
| race              |           0    |         9588 | oai_enrollee01   | subject |
| ethnicity         |           0    |         9588 | oai_enrollee01   | subject |
| site              |           0    |         9588 | oai_enrollee01   | subject |
| e_cohort          |           0    |         9588 | oai_enrollee01   | subject |
| bmi               |           0.08 |         9580 | oai_oarisk01     | subject |
| height_av         |           1.75 |         9420 | oai_oarisk01     | subject |
| weight_met        |           0.08 |         9580 | oai_oarisk01     | subject |
| famhxkr           |           1    |         9492 | oai_oarisk01     | subject |
| koos_qol          |           0.02 |         9586 | oai_koos_womac01 | subject |
| physical          |           1.29 |         9464 | oai_sf1201       | subject |
| mental            |           1.29 |         9464 | oai_sf1201       | subject |
| pase              |           0.6  |         9530 | oai_pase01       | subject |
| cesd              |           1.36 |         9458 | oai_ces_d01      | subject |
| w20mpace          |           0.44 |         9546 | oai_physfunct01  | subject |
| w400mtim          |           4.82 |         9126 | oai_physfunct01  | subject |
| cspace            |           5.05 |         9104 | oai_physfunct01  | subject |
| womac_pain        |           0.03 |         9585 | oai_koos_womac01 | knee    |
| womac_stiffness   |           0.06 |         9582 | oai_koos_womac01 | knee    |
| womac_disability  |           0.42 |         9548 | oai_koos_womac01 | knee    |
| womac_total       |           0.51 |         9539 | oai_koos_womac01 | knee    |
| koos_pain         |           0.05 |         9583 | oai_koos_womac01 | knee    |
| koos_symptoms     |           0    |         9588 | oai_koos_womac01 | knee    |
| knee_surgery_ever |           0.18 |         9571 | oai_oarisk01     | knee    |

## 6. Hasta düzeyinde veri bölümü

- Bölme hasta kimliğine göre yapıldı (aynı hastanın iki dizi her zaman aynı bölümde); hastanın en yüksek KL derecesine göre katmanlandı; tohum = 2026.
| split   |   hasta |   diz |   KL eksik |    0 |    1 |    2 |   3 |   4 |
|:--------|--------:|------:|-----------:|-----:|-----:|-----:|----:|----:|
| test    |     719 |  1438 |         96 |  528 |  246 |  354 | 170 |  44 |
| train   |    3355 |  6710 |        443 | 2412 | 1115 | 1656 | 877 | 207 |
| val     |     720 |  1440 |         96 |  508 |  236 |  364 | 192 |  44 |

- Sızıntı kontrolü: bir hastanın bulunduğu en fazla bölüm sayısı = 1 (1 olmalı).

## 7. Eşleşmeyen / eksik kayıtlar

| Neden | Kayıt |
|---|---|
| verified image, no KL reading for this knee | 635 |

Ayrıntı: `reports/unmatched_records.csv`.

