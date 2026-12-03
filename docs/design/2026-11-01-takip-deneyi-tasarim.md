# Tasarım: Takip deneyi — eklem boşluğu değişiminin ölçümü (4. yıl röntgenleri)

Durum: **ön kayıt — 4. yıl ölçüm sonuçları görülmeden yazıldı** · Tarih: 2026-11-01

- Kullanıcı deneyin tarifini onayladı ("Tarif doğru") ve uygulamayı bana bıraktı ("en iyi nasıl yapılacaksa").
- Bu belgedeki ayrıntılar benim kararlarım. Sonuçlar görüldükten sonra bir karar değişirse, değişiklik tarihiyle ve gerekçesiyle `docs/research_log.md`'ye yazılır; ilk hâli silinmez.

İlgili belgeler: `docs/design/2026-10-30-jsw-mm-ve-prognoz-tasarim.md`, `docs/research_log.md`, `reports/part1_jsw_measurement.md`

---

## 1. Amaç

1. **Ana soru:** Parça 1'de eğitilen CNN, **hiç yeniden eğitilmeden**, başlangıç (V00) ve 4. yıl (V06) röntgenlerinden eklem boşluğundaki değişimi (Δ = V06 − V00) ne kadar doğru ölçüyor?
   - Referans (cevap anahtarı): OAI uzmanlarının iki okuması arasındaki değişim (proje 16, medial minimum JSW).
2. **Karşılaştırma:** Aynı soruyu makale tarifiyle yazdığımız geleneksel yöntem için de sorarız. İki yöntemi **değişimi ölçmede** karşılaştırırız. Bu, hocanın istediği "geleneksel yöntem ve bizim yöntemimiz" karşılaştırmasının ikinci ayağıdır; birinci ayak Parça 1'deki tek seferlik ölçüm.
3. **Yan soru:** CNN, eğitimde hiç görmediği cihazlarda tek seferlik ölçümde de doğru mu?
   - 4. yılda görüntülerin yaklaşık %65'i başlangıçta olmayan üreticilerden geliyor: GE Healthcare, Siemens ve FUJIFILM Corporation.
   - 867 görüntü DX (dijital) türünde; başlangıçta bu tür yoktu.

## 2. Hedef olmayanlar

- **Tahmin (Parça 2).** 4. yıl görüntüleri hiçbir tahmin modeline girdi olarak verilmez.
- **CNN'i yeniden eğitmek** ya da 4. yıl verisiyle herhangi bir ayar yapmak.
- KL sınıflandırması.

## 3. Başarısızlık sayılacaklar

- 4. yıl uzman ölçümlerine bakılarak herhangi bir ayar, eşik, yapılandırma ya da dışlama kararı verilmesi.
- Kırpma algoritmasında değişiklik gerekirse, bu değişiklik **yalnızca etiketsiz görsel kırpma kontrolüne** dayanabilir ve kaydedilir.
- Sentetik veri ya da çalıştırılmadan yazılmış sayılar.

## 4. Veri

- **Kohort:** Parça 2 kohortu: 4.881 diz, 2.826 hasta. Train, val ve test grupları Parça 1 ve 2'deki gibi.
- **4. yıl görüntüleri:** 2.826 bilateral PA röntgen, hepsi doğrulandı (`data/manifests/xray_archive_verification_v06.csv`). Her görüntü, uzmanın 4. yıl okumasındaki barkodla aynı görüntü.
- **Referans** (`data/processed/part2_cohort.csv`):
  - `mjsw0`: V00 uzman ölçümü (ham);
  - `mjsw48`: V06 uzman ölçümü (ham);
  - `delta_mm`: ikisinin farkı;
  - `event`: Δ ≤ −0,7 mm.
- **Kırpıntılar:**
  - V00 kırpıntıları zaten var.
  - V06 kırpıntıları aynı algoritmayla üretilir (`scripts/08_crop_knees.py`): 140 mm, 0,14 mm/piksel, algoritma parametreleri değiştirilmeden.
- **Taraf kontrolü:**
  - V00'da R/L kurşun işaretleriyle "hastanın sağ dizi görüntünün sol yarısında" kuralı doğrulanmıştı.
  - V06'daki her üretici ve modaliteden örnek alınıp bu kural görsel olarak yeniden kontrol edilir. Yeni cihazlara özellikle bakılır.
  - Ters yönde bir örnek çıkarsa, kural o cihaz için düzeltilir ve kaydedilir.
- **Kırpma kontrolü:** V00'daki yöntemle yapılır.
  - Otomatik işaretli kırpıntıların hepsi ve işaretsizlerden rastgele bir örneklem görsel olarak kontrol edilir.
  - Hatalı bulunan kırpıntı `crop_usable = False` olur.
  - Bir dizin iki ziyaretten birinde kullanılabilir kırpıntısı yoksa, o diz analizden çıkar. Çıkan dizlerin sayısı raporlanır.

## 5. Ölçek

- CNN ve geleneksel yöntem, kırpıntının fiziksel ölçeğinde (DICOM piksel aralığı) mm ölçer. OAI'nin ham değerleri ise `impixsz` ile hesaplanmış.
- Değişim **OAI ham ölçeğinde** karşılaştırılır, çünkü 0,7 mm eşiği bu ölçekte tanımlı.
- Her ziyaret kendi oranıyla çevrilir: `ham = kırpıntı ölçeği × (impixsz / DICOM piksel aralığı)`.
  - V00'da bu oran Swissray cihazında ≈ 1,116, diğerlerinde ≈ 1.
  - V06'da bütün cihazlarda 1,000 (2026-11-01 kontrolü).
- Aynı çevirme her iki yönteme uygulanır.
- `impixsz` ya da piksel aralığı eksik olan diz analizden çıkar.

## 6. Ölçümler

**CNN:**
- Her diz iki ziyarette de **aynı modelle** ölçülür.
  - Train dizlerini, o dizi eğitimde görmemiş kat modeli ölçer.
  - Val ve test dizlerini tam model ölçer.
- V00 tahminleri mevcut çıktıdan alınır (`data/processed/part1_cnn_preds.csv`). V06 tahminleri aynı modellerle yeni yapılır.
- 17 hedef tahmin edilir. Birincil hedef `mcmjsw` (medial minimum JSW).

**Geleneksel yöntem:**
- Parça 1'de val'de seçilen yapılandırma kullanılır: 100 mm görüş alanı / 224 piksel.
- Şablon ve `gap_benchmark` Parça 1'deki gibi train KL 0 V00 dizlerinden alınır.
- **Birincil kural:** makalenin Algoritma 3, satır 7–10 kuralı **açık** (`farther_tibia=True`). Gerekçe: makalenin yazdığına en sadık hâli bu. Karar makale metnine ve V00 val sonucuna dayanıyor (val MAE 1,18 → 1,00 mm); 4. yıl verisi görülmeden verildi.
- **İkincil kural:** v2 (Parça 1'de raporlanan hâli).
- İki ziyaret de aynı kuralla ölçülür.

**Lateral taraf:** ikincil, sadece tanımlayıcı.

## 7. Analiz kümeleri

- **Ana küme:** val + test dizleri (tam model), en fazla 1.429 diz.
- **Destekleyici küme:** train dizleri (kat modelleri), en fazla 3.452 diz.
- **Kafa kafaya karşılaştırma:** her iki yöntemin de her iki ziyarette ölçebildiği dizler.
- Her yöntemin kapsamı (iki ziyarette de ölçebildiği dizlerin oranı) ayrıca raporlanır.

## 8. Ölçütler

- **Değişim uyumu:**
  - MAE(Δ_yöntem − Δ_uzman);
  - ortalama sapma ve Bland–Altman sınırları;
  - CCC(Δ) ve Pearson r.
- **İlerlemeyi yakalama:**
  - Referans, uzmanın olayı (Δ ≤ −0,7 mm).
  - Skor −Δ_yöntem; buradan AUC hesaplanır.
  - Ayrıca yöntemin kendi Δ ≤ −0,7 mm eşiğinde duyarlılık ve özgüllük.
- **Değişime duyarlılık:** SRM = ortalama Δ / Δ'nın standart sapması. Her yöntem ve uzman için ayrı hesaplanır.
- **V06 tek seferlik doğruluk:** yöntemin V06 ölçümü ile uzmanın V06 ölçümü karşılaştırılır (MAE, CCC). Cihaz grubuna göre ayrılır: başlangıçta görülmüş üretici / görülmemiş üretici.
- **Güven aralıkları:** hasta düzeyinde eşleştirilmiş bootstrap, 2.000 tekrar, tohum 2026 (`kneeoa.metrics.paired_bootstrap`).

## 9. Birincil sonuç ve başarı ölçütü (ön kayıt)

- **Birincil sonuç:** Ana kümede, kafa kafaya karşılaştırma dizlerinde MAE_Δ(CNN) − MAE_Δ(geleneksel, Algoritma 3 kuralı açık).
- **Başarı:** %95 güven aralığı tamamen 0'ın altındaysa → **"CNN, eklem boşluğu değişimini geleneksel yöntemden daha doğru ölçüyor."**
- Aralık 0'ı içeriyorsa → **"Bu veride CNN'in değişim ölçümündeki üstünlüğü gösterilemedi."**
- Aralık tamamen 0'ın üstündeyse → **"Bu veride CNN'in değişim ölçümündeki üstünlüğü gösterilemedi; geleneksel yöntem değişimi anlamlı ölçüde daha doğru ölçüyor."** (Bu üçüncü durum 2026-11-01'de, sonuçlar görülmeden eklendi.)
- Her durum olduğu gibi raporlanır.
- **İkincil sonuçlar** (anlamlılık iddiası yok, tanımlayıcı):
  - AUC farkı ve SRM;
  - cihaz alt grupları; KL 0–1 / KL ≥ 2; `incstps` = 0 / 1;
  - v2 kuralıyla geleneksel yöntem;
  - destekleyici küme.

## 10. Önceden bilinen sınırlılıklar

- Uzmanın değişimi de iki okumanın farkı ve kendi hatası var. Hiçbir yöntem uzman değişimiyle bu gürültüden daha iyi uyuşamaz.
- `incstps` (konumlama tutarsızlığı) değişimi etkiler; alt grup olarak raporlanır.
- Cihaz değişimi hem uzman hem yöntem ölçümünü etkileyebilir.
- Test dizlerinin V00 görüntüleri Parça 1'de bir kez kullanıldı. Burada yeni bir soru (değişim) soruluyor ve hiçbir seçim yapılmıyor.

## 11. Çıktılar

- **Betikler:**
  - V06 görüntü tablosu;
  - `05`, `08`, `09`, `10` numaralı betiklere `--visit V06` seçeneği;
  - takip ölçüm ve değerlendirme betikleri.
- **Veri:** `data/processed/knee_crops_v06/`, `knee_crops_v06.csv`, `takip_measurements.csv`.
- **Rapor:** `reports/takip_change.md` ve şekiller (Δ saçılım grafiği, Δ Bland–Altman, ROC).
- `docs/research_log.md` her adımda güncellenir.

## 12. Kimin kararı

**Kullanıcı:**
- Takip deneyi yapılacak.
- Tüm kohortun 4. yıl röntgenleri alınacak.
- Tarif onaylandı; uygulama bana bırakıldı.

**Benim kararlarım:**
- Ölçek çevirmesi (§5).
- Birincil kural ve birincil sonuç (§6, §9).
- Analiz kümeleri (§7) ve ölçütler (§8).
- Dışlama kuralları (§4, §5).
- Taraf ve kırpma kontrolünün yöntemi (§4).
