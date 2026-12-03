# Araştırma günlüğü

Bu dosya projede **yapılan her şeyi** sırasıyla kaydeder: ne yapıldı, nasıl yapıldı, sonuç ne çıktı, hangi karar verildi. Amaç, makaleyi yazarken hangi çalışmanın makaleye gireceğine sonradan karar verebilmek.

Her kaydın sonunda bir **makale önerisi** etiketi var:

| Etiket | Anlamı |
|---|---|
| **Ana bulgu adayı** | Makalenin ana katkısı olabilir |
| **Yöntem** | Makalenin "Materyal ve Yöntem" bölümünde anlatılmalı |
| **Ek/ön bulgu** | Kısa bir paragraf, ek (supplementary) materyal veya tartışmada yer alabilir |
| **İç kayıt** | Makaleye girmez; tekrar üretilebilirlik için tutulur |

Sayılar, ilgili betiklerin gerçek çıktılarından alınmıştır. Ayrıntılı tablolar `reports/` klasöründedir.

---

## 2026-10-22 — Klinik paket ve referans makale

- NIH NDA'dan `OAIKneeClinical2026` paketi (ID 1250987) indirildi: 22 veri dosyası, 21 OAI veri yapısı. Dosya boyutları paket manifestiyle birebir doğrulandı. Paket `data/raw/OAIKneeClinical2026/` klasörüne taşındı.
- Referans makale okundu: Helaly ve ark., MBEC 2025.
  - **Yöntem:** Eğitimsiz bir hat. Sırasıyla CLAHE, eğitimsiz kullanılan DexiNed kenar bulucu, kural tabanlı JSN yüzdesi, interkondiler osteofit sayımı ve KL kural tablosu.
  - **Veri ve sonuçlar:** Chen 2018 setinden 450 görüntü. JSN %87,65, osteofit ~%80, KL %72,27; sonuç tablosunda yalnızca KL1–4 var.
  - **Yazarların belirttiği sınırlılıklar:** Klinik veri yok, osteofit boyutu ölçülmüyor, ölçümler kalibrasyonsuz (piksel).
- Makale önerisi: **İç kayıt.** Referans makalenin özeti "İlgili çalışmalar" bölümünde kullanılır.

## 2026-10-24 — Görüntülerin seçimi, indirilmesi ve doğrulanması

- **Seçim:** NDA web arayüzünde X-ray için toplu filtre bulunamadı. Bunun yerine `OAIBaselineImages` paketinin (1251006) içindeki `image03.txt` tablosu kullanıldı. `image_modality = X-Ray` ve `image_description = Bilateral PA Fixed Flexion Knee` koşuluyla **4.794 arşiv / 4.794 katılımcı** seçildi.
- **İndirme:** Resmî `downloadcmd -t` ile **47,15 GB** indirildi, 0 hata. Manifestte boyutu "1" görünen 124 arşiv de gerçek boyutlu çıktı.
- **Doğrulama:** **4.794/4.794 arşiv sağlam.** Her arşiv için şunlar kontrol edildi:
  - gzip/tar bütünlüğü,
  - tek DICOM dosyası,
  - `PatientID` = OAI kimliği ve `AccessionNumber` = barkod,
  - seri açıklaması ve vücut bölgesi,
  - piksel verisinin okunabilmesi.

  Cihazlar: AGFA/Agfa-Gevaert/Swissray/Fuji (CR) ve LS100/bilinmeyen (RG). Piksel aralığı 0,10–0,20 mm.
- **Eşleştirme:** Görüntünün `accession_number` alanı, KL/JSW tablolarındaki `barcode` alanına eşit. V00'daki 4.506 KL barkodunun ve 3.469 JSW barkodunun **hepsi** eşleşti.
  - **Diz sayıları:** 9.588 diz satırı; KL ve JSN notu olan 8.953, mm mJSW olan 6.187.
  - **Sağ/sol yerleşimi:** 42 görüntüde R/L kurşun işaretiyle kontrol edildi; ters yönde örnek bulunmadı.
  - **Okuma projeleri:** KL/OARSI için 15 (yoksa 37), JSW için 16, FTA için 17. Projeler arası KL uyumu 15–37 için %98,9.
- **Hasta düzeyinde bölme:** 4.794 hasta için eğitim 3.355 / doğrulama 720 / test 719. Bölme sabit, hasta düzeyinde ve en yüksek KL'ye göre katmanlı.
- Makale önerisi: **Yöntem.** Veri kaynağı, seçim kuralı, eşleştirme ve bölme yöntemi anlatılmalı.

## 2026-10-27 — Diz bölgesinin kırpılması

- **Yöntem:** Eğitimsiz eklem çizgisi bulma. Femur alt kenarı (parlak→karanlık) ile hemen 2–6 mm altındaki tibia üst kenarı (karanlık→parlak) bir yatay kenar çifti oluşturur; yöntem bu çifti arar. Kırpıntı: eklem merkezli 140 × 140 mm, 1000 × 1000 piksel (0,14 mm/piksel), 16 bit.
- **Geliştirme:** Yöntem dört sürümde geliştirildi.
  - İlk sürümün hataları: görüntü kenarındaki ışınlama sınırı artefaktı.
  - Denenip geri alınan iki kural: "bacak dışı kenar yoğunluğu" ve "sabit karanlık eşiği". İkisi de doğru dizleri bozdu.
  - Son kural: kenar bölgesinde ve dokusuz bir aday bulunursa arama tekrarlanır.
- **Görsel kontrol:**
  - işaretsiz dizlerden rastgele 192 diz: **192/192 doğru** (%95 güvenle hata oranı en fazla %1,9),
  - otomatik işaretli 198 diz: 165 doğru, 33 hatalı,
  - son sürümde konumu değişen 25 diz: 25/25 doğru.
- **Kullanılabilir kırpıntı:** 9.555. KL notu olanlar: **8.926** (eğitim 6.251 / doğrulama 1.336 / test 1.339).
- Yerel görüntüleyici sayfası hazırlandı: `data/processed/crop_viewer/index.html`.
- Makale önerisi: **Yöntem** (kırpma kuralı ve QC sonuçları). Dört sürümün ayrıntısı **iç kayıt**.

## 2026-10-29 — Novelty yönünün belirlenmesi

- **Karar (kullanıcı):** "Aynı tür modelle makaleden daha yüksek doğruluk" hedefi bırakıldı. Novelty, aynı konuda **makalenin ortaya koymadığı yeni bulgular** olacak. Birden fazla novelty olabilir, ama birbirine bağlı bir hikâye oluşturmalılar.
- **Takip verisinin varlığı kontrol edildi** (ilk röntgeni ve kırpıntısı olan dizler):
  - KL 0–1 olup 4 yılda KL ≥ 2'ye ilerleyen: 386/4.176 (%9,2).
  - KL 2–3 olup 4 yılda kötüleşen (KL veya medial JSN artışı): 726/2.770 (%26,2).
  - mm mJSW değişimi:

    | Süre | İki zamanda ölçümü olan diz | Ortalama değişim | ≥ 0,7 mm daralan |
    |---|---|---|---|
    | 1 yıl | 5.755 | −0,06 mm | %8,9 |
    | 2 yıl | 5.407 | −0,19 mm | %14,3 |
    | 4 yıl | 4.935 | −0,40 mm | %24,6 |
    | 8 yıl | 3.619 | −0,65 mm | %36,1 |

  - 8. yılda KL okumaları neredeyse yalnızca başlangıçta KL 0–1 olan dizlerde var. Bu tablodan görülüyor; nedeni belgeden doğrulanmadı.
- **Karar:** Sonraki yılların röntgenleri şimdilik indirilmeyecek. Takip ölçümleri (mm dahil) tablolarda hazır.
- Makale önerisi: **Ana bulgu adayı** için gerekçe (4 yıllık daralma hedefi). Takip verisi tablosu **Yöntem** bölümünde kullanılabilir.

## 2026-10-29/30 — Osteofit boyutunu mm olarak ölçme denemesi (fizibilite)

- **Amaç:** Makalenin "ileride yapacağız" dediği osteofit boyutu ölçümünü kırpıntılardan mm olarak yapmak. Ölçüm, OAI'nin 0–3 osteofit notlarıyla kontrol edildi. Mm cinsinden gerçek değer (cevap anahtarı) yok.
- **Yöntem:**
  - Sol dizler aynalanarak iç taraf hep aynı yana getirildi.
  - Kemik dış kenarı dinamik programlama ile sürekli kontur olarak izlendi. İlk deneme olan satır bazlı eşikleme çalışmadı.
  - Eklemden uzak kenarın normal çizgisine göre, eklemin yanındaki taşma mm olarak ölçüldü. Dört köşe ayrı ölçüldü.
- **Başarı ölçütü (baştan konuldu):** Tibianın iç köşesinde ayırt etme gücü (AUC, not ≥ 2'ye karşı 0) ≥ 0,85 ve notla düzenli artış.
- **Tur 1** (eğitim grubundan 2.000 diz): en iyi ölçüm tibia iç köşe AUC **0,74**, Spearman ρ 0,26. Tipik değer not 0'da 3,3 mm, not ≥ 2'de 5,0 mm. Femurun dış köşesinde ilişki yok.
- **Tur 2** (eğitim 3.866 diz): alan, boyuta göre ölçekleme, sağlıklı şekil şablonu ve tibia–femur hizası denendi; hiçbiri anlamlı iyileşme getirmedi. En iyi ölçüm (tepe taşması) tibia iç köşede eğitimde AUC 0,76.
- **Bağımsız kontrol:** En iyi ölçüm, ölçüm tasarlanırken hiç bakılmayan doğrulama grubunda (827 diz) bir kez denendi. AUC: tibia iç 0,73, tibia dış 0,77, femur iç 0,62, femur dış 0,46.
- **Sonuç:** İlişki gerçek ve tekrarlanabilir, ama zayıf; ölçüt (0,85) sağlanmadı. Osteofit mm ölçümü ana novelty değil. 4. yıl görüntüleri bu amaçla indirilmeyecek.
- Makale önerisi: **Ek/ön bulgu.** Makalenin belirttiği "gelecek çalışma" konusunun basit kenar tabanlı yöntemle neden zor olduğunu gösterir. Baştan konulan ölçüt ve bağımsız doğrulama sonucu birlikte raporlanmalı. Kod: `spikes/osteophyte_mm/`.

## 2026-10-30 — Parça 1 etiketleri ve ölçek kontrolü (plan Görev 3)

- OAI baseline JSW etiketleri (proje 16) kullanılabilir kırpıntılarla barkod üzerinden eşleştirildi: 6.220 diz. Medial mJSW etiketi kullanılabilir olan 6.136 diz (eğitim 4.317 / doğrulama 914 / test 905). Kemik kemiğe (mJSW = 0) 80 diz geçerli değer olarak tutuldu; ölçülemeyen 22 diz maskelendi.
- **Bulgu:** OAI'nin JSW hesabında kullandığı piksel boyutu (`impixsz`) beş cihaz tipinde DICOM `PixelSpacing` ile birebir aynı. **Swissray** görüntülerinde (965 diz) ise %11,6 daha büyük (oran ≈ 1,116). Hedefler kırpıntı ölçeğine çevrildi (`ham × DICOM/impixsz`), böylece her iki yöntem aynı ölçekte kıyaslanacak. Swissray için hangi piksel boyutunun fiziksel olarak doğru olduğu bilinmiyor; mutlak mm değerleri bu alt grupta bu belirsizliği taşır ve ayrıca raporlanacak.
- `impixsz` eksik 21 diz maskelendi. Rapor: `reports/part1_scale_check.md`.
- Makale önerisi: **Yöntem** (ölçek uyumu). Swissray farkı **Ek/ön bulgu** olabilir: OAI verisiyle çalışan diğer araştırmacılar için de önemli bir uyarı.

## 2026-10-30 — Makalenin kenar modeli DexiNed (plan Görev 4)

- DexiNed, kornia 0.8.1 kütüphanesindeki resmî uyarlamadan alındı (Apache-2.0; resmî depo xavysp/DexiNed, MIT lisanslı). BIPED ile eğitilmiş 10. epok ağırlıkları (`DexiNed_BIPED_10.pth`, sha256 `bd4c603e…681e74`) mimariyle birebir eşleşerek yüklendi. Diz verisiyle hiç eğitilmedi; makaledeki gibi eğitimsiz kullanılıyor.
- Ön ve son işlem resmî test betiğindeki gibi: BIPED ortalama piksel çıkarma, sigmoid, 0–255 ölçekleme, ters çevirme (beyaz zemin üzerinde koyu kenarlar).
- Görsel kontrol: CLAHE (2,0; 8×8) + DexiNed + eşik 100 zinciri KL 0, 2 ve 4 dizlerde femur ve tibia eklem kenarlarını makaledeki Şekil 4'e benzer biçimde verdi.
- Makale önerisi: **Yöntem** (geleneksel yöntemin yeniden uygulanması).

## 2026-10-30 — Makalenin geleneksel JSW yöntemi bizim verimizde (plan Görev 5)

- Makalenin hattı yeniden uygulandı: CLAHE → DexiNed → eşik 100 → şablon eşleştirmeyle interkondiler bölge → 8 bölge → femur/tibia kenar izleme (Algoritma 1–4) → medial ve lateral en dar eklem aralığı (mm). Makalede açık kalan her ayrıntı için verilen karar `reports/part1_traditional_selection.md`'de listelendi.
- Gerçek dizlerde görülen iki uygulama hatası, önce onları yeniden üreten testler yazılarak düzeltildi: (1) femur ve tibia izleri aynı kenar çizgisine çöküyordu (iz birkaç sütunda ölüyordu); (2) başlangıç çifti kısa kenar kırıntılarına takılıyordu. Makale metnindeki iki kural da eklendi: başlangıç kenarı en az yarım bölge boyunca sürmeli (Algoritma 2), boşluk atlarken en fazla gap/2 kayma (Algoritma 3).
- Sabitler train kümesinden: `gap_benchmark` = KL 0 dizlerde OAI mJSW medyanı 4,614 mm (950 diz); şablon = ilk 50 KL 0 dizin interkondiler bölgesi (24 × 30 mm).
- Dört yapılandırma (görüş alanı 140 / 100 mm × girdi 224 / 1000 px) val'deki 914 dizde ölçüldü. **Seçim kuralı düzeltildi:** ilk kuralda ortak küme dört yapılandırmadan hesaplanınca 22 dize düştü ve dizlerin yalnızca %11,8'ini ölçebilen bir ayar seçildi. Yeni kural: dizlerin en az %50'sini ölçemeyen ayar aday olamaz; adaylar ortak dizlerde (427 diz) MAE ile karşılaştırılır. Seçilen: **100 mm / 224 px** (val medial MAE 1,18 mm, kapsam %82). Seçim, eşik %12–%80 arasında değiştirilse de aynı kalıyor. Hatalı ilk sonuç silinmedi, `archive/` klasörlerinde saklanıyor.
- Test dizleri (905) yalnızca bu ayarla ölçüldü (medial kapsam %82,7); test metriği henüz hesaplanmadı (Görev 7).
- **Bulgu:** geleneksel yöntem tam da daralmış dizlerde başarısız oluyor (val kapsamı KL 0–2'de ~%87, KL 3'te %73, KL 4'te %51; ölçemediği dizlerin OAI ortalaması 3,32 mm, ölçtüklerininki 4,22 mm). Ölçtüğü dizlerde de ortalama 1 mm dar ölçüyor (OAI ile r = 0,51). Bu yüzden Görev 7'de karşılaştırma hem iki yöntemin de ölçtüğü dizlerde hem de tüm dizlerde (kapsamla birlikte) raporlanacak.
- Makale önerisi: **Yöntem** (geleneksel yöntemin uygulanması ve seçim kuralı). Kapsamın KL ile düşmesi **Ana bulgu adayı** karşılaştırmasının bir parçası: makalenin yöntemi, en çok ihtiyaç duyulan dizlerde ölçüm veremiyor.

## 2026-10-30 — CNN ile mm eklem aralığı ölçümünün eğitimi (plan Görev 6)

- Model: ImageNet ağırlıklı ResNet-34, 512 px kırpıntıdan 17 OAI JSW hedefini (medial mJSW dahil) mm olarak tahmin ediyor. Eğitimde yatay çevirme yok (medial ile lateral yer değiştirirdi). Erken durdurma: val medial mJSW hatası 5 tur iyileşmezse durur, en iyi tur saklanır.
- **Tam model** (4.331 train dizi): 24 turda durdu, en iyi tur 19, val medial mJSW hatası (MAE) **0,194 mm**. Karşılaştırma: makalenin geleneksel yöntemi val'de 1,18 mm (Görev 5). Bu sayılar val'den; resmi karşılaştırma testte (Görev 7).
- **Kat modelleri** (train hastaları 5 kata bölündü; her model 4 katla eğitilip yalnızca kendi katındaki dizleri tahmin ediyor; Parça 2'de train dizlerinin görüntü özellikleri buradan geliyor): val MAE 0,281 / 0,251 / 0,231 / 0,208 / 0,209 mm.
- Doğrulama: 6.220 dizin hepsi için tek tahmin var. Val (931) ve test (914) tam modelden, train dizleri (4.375) kendi katlarının modelinden. Hiçbir kat modeli tahmin ettiği hastaların dizleriyle eğitilmedi; hiçbir val/test dizi hiçbir modelin eğitimine girmedi. Test için yalnızca tahmin üretildi, metrik hesaplanmadı.
- Val hatası turdan tura belirgin oynuyor (ör. 0,194 → 0,381 → 0,271). Saklanan model val'de en iyi olan tur olduğu için val hatası iyimser; testte biraz daha yüksek çıkması beklenir.
- Kat modelleri tam modelden zayıf (daha az veriyle eğitiliyor). Bu yüzden Parça 2'de train dizlerinin görüntü özellikleri val/test dizlerininkinden daha gürültülü. Yöntem önceden belirlendiği gibi kalıyor; Parça 2 raporunda sınırlılık olarak yazılacak.
- Süreç notları: ilk eğitim, çalıştırıldığı oturum kapanınca 20. turda öldü ve kayıt yoktu. Eğitim artık her turdan sonra kaydediliyor ve oturumdan bağımsız çalışıyor. Mac kapak kapalıyken iki kez uykuya geçti (11:26–14:50 ve 16:44–21:50); eğitim her seferinde kaldığı yerden sürdü. Temsil dosyası (`part1_cnn_embed.npz`) Görev 8'in güvenli okuma moduna uygun biçimde yeniden yazıldı; değerler birebir aynı, orijinali `data/processed/archive/` altında.
- Sınırlılık (rapora): tüm sonuçlar OAI içinden. Başka hastane veya cihaz verisiyle dış doğrulama yapılmadı.
- Makale önerisi: **Yöntem**.

## 2026-10-30 — Parça 1 sonucu: CNN ve makalenin yöntemi test dizlerinde (plan Görev 7)

- Test kümesi bu analizde **bir kez** kullanıldı (`scripts/15_evaluate_part1.py`, `reports/part1_jsw_measurement.md`). Referans: OAI uzman ölçümü (proje 16). Medial etiketi olan 905 test dizi.
- **Ana sonuç (iki yöntemin de ölçtüğü 748 dizde, medial minimum JSW):** CNN MAE **0,178 mm** (CCC 0,972, r 0,973); makalenin geleneksel yöntemi MAE **1,207 mm** (CCC 0,328, r 0,477). Fark **−1,029 mm**, %95 GA [−1,107; −0,955] (hasta düzeyinde eşleştirilmiş bootstrap, 2000 tekrar). CNN 905 dizin hepsinde: MAE 0,185 mm, CCC 0,976.
- **Başarı ölçütü (tasarım 7.5, sonuç görülmeden yazıldı): SAĞLANDI.** Fark aralığı tamamen 0'ın altında ve CCC(CNN) ≥ 0,80.
- Geleneksel yöntem dizlerin %82,7'sini ölçebildi. Ölçtüklerinde ortalama 1,06 mm dar ölçüyor (Bland–Altman uyum sınırları −3,3 … +1,2 mm). Ölçümleri 0,446 mm'lik piksel basamaklarında; saçılım grafiğinde yatay şeritler olarak görünüyor.
- **KL'ye göre:** KL 3–4'te geleneksel yöntemin kapsamı %65'e düşüyor. CNN tüm dizleri ölçüyor; hatası KL 0–1'de 0,15 mm, KL 3–4'te 0,28 mm (daralmış dizlerde CNN de zorlanıyor ama farkı koruyor).
- **Lateral** (OAI lateral profilinin minimumu, yaklaşık hedef): CNN 0,284 mm, geleneksel 1,441 mm (746 ortak diz).
- **Cihazlara göre** CNN MAE 0,17–0,20 mm; belirgin bir cihaz etkisi yok. (DICOM'da aynı üretici iki farklı adla geçiyor: "AGFA" ve "Agfa-Gevaert AG"; ayrı satır olarak bırakıldı.)
- **Kemik kemiğe 7 diz** (OAI mJSW = 0): CNN ortalama 1,11 mm geniş ölçüyor; geleneksel yöntem bunların yalnızca 3'ünü ölçebildi (2,83 mm). OAI değeri sabit 0 olduğu için bu satırda r ve CCC tanımsız.
- Test sonucu val'e yakın (CNN val 0,194 → test 0,185 mm; geleneksel val 1,18 → test 1,21 mm). Aşırı uyum işareti yok.
- **Yorum sınırları (rapora):** (1) Referans OAI'nin kendi ölçümü. CNN bu ölçümü yeniden üretmeyi öğrendi, o yüzden sonuç "OAI uzman ölçümüyle uyum" diye yazılmalı. (2) Karşılaştırma eşit koşullarda değil: CNN OAI etiketleriyle eğitildi, makalenin yöntemi eğitimsiz. Asıl mesaj, mm ölçümü için öğrenen yöntemin kural tabanlı hattan çok daha doğru ve kapsamlı olması. (3) Geleneksel yöntem makaledeki tarife göre bizim yeniden uygulamamız; yazarların kodu değil. (4) Swissray cihazında ölçek belirsizliği var (`reports/part1_scale_check.md`).
- Makale önerisi: **Ana bulgu adayı**.

## 2026-10-30 — Parça 2 sonucu: 4 yıllık medial eklem aralığı kaybının tahmini (plan Görev 9)

- Test kümesi bu analizde **bir kez** kullanıldı (`scripts/17_prognosis_models.py`, `reports/part2_prognosis.md`). Test: 718 diz, 163 olay (48 ayda medial mJSW kaybı ≥ 0,7 mm).
- Dört set de önceden belirlendiği gibi eğitildi. Her set ve görev için doğrusal model ile gradyan artırma train'de ayarlandı, val'de iyi olan seçildi.

| Set | Test AUC | PR-AUC | Brier | Sürekli MAE (mm) | R² |
|---|---|---|---|---|---|
| A (klinik) | 0,562 | 0,280 | 0,175 | 0,552 | 0,04 |
| A+G (klinik + röntgen) | 0,642 | 0,337 | 0,168 | 0,541 | 0,09 |
| B (klinik + uzman ölçümleri) | 0,731 | 0,443 | 0,156 | 0,508 | 0,18 |
| B+G (hepsi) | 0,730 | 0,445 | 0,155 | 0,515 | 0,15 |

- **Ana soru (B+G − B):** ΔAUC **−0,001**, %95 GA [−0,009; 0,008]; ΔMAE +0,007 mm [−0,008; 0,022]. Tasarım 8.5'e göre yorum: **"Bu veride ek bilgi saptanmadı."**
- **Yan sorular:**
  - A+G − A: ΔAUC **+0,079** [0,033; 0,127]. Röntgenden çıkarılan bilgi, yalnız klinik bilgiye anlamlı katkı yapıyor.
  - A+G − B: ΔAUC −0,089 [−0,142; −0,035]. Röntgenden çıkarılan bilgi uzman okumalarının yerini tutmuyor.
  - B − A: ΔAUC +0,168 [0,107; 0,232]. Uzman ölçümleri klinik bilgiye en büyük katkıyı yapıyor.
- **Alt gruplar (test AUC):** KL 0–1'de B 0,802, B+G 0,797; A 0,586 → A+G 0,680. KL ≥ 2'de B 0,662, B+G 0,663.
- **Permütasyon önemi (B+G, ilişki):** en belirleyici olanlar baseline `mcmjsw` ve OARSI medial JSN derecesi (`xrjsm`). G özelliklerinin katkısı küçük (`g_jsw250`, `g_pc1`).
- **Yorum:** CNN uzman mJSW ölçümünü çok iyi yeniden üretiyor (Parça 1, CCC 0,97). Muhtemel açıklama: G, B'nin zaten taşıdığı bilginin büyük ölçüde tekrarı. (Bu açıklama doğrudan sınanmadı; G'nin train ile val/test arasındaki tutarsızlığı da katkıyı küçük gösterebilir. Bkz. 2026-10-31 kaydı.) Uzman okumaları yokken röntgen (G) klinik modele anlamlı bilgi ekliyor; ama KL, OARSI dereceleri ve açı gibi okumaların hepsini karşılamıyor.
- Kalibrasyon makul; en üst dilimde hafif fazla tahmin var.
- Sınırlılıklar raporda: train dizlerinde G daha gürültülü (kat modelleri); B'de baseline mJSW var ve sonuç da değişim (ortalamaya gerileme); değişim iki okumanın farkı; yalnızca OAI içi doğrulama.
- Teknik not: günlükte sklearn/numpy matris çarpımı "invalid value" uyarıları var. Bütün tahminler sonlu; uyarılar macOS matris kütüphanesinin bilinen yalancı uyarısı (Görev 8'de bağımsız hesapla doğrulandı).
- Makale önerisi: **Ana bulgu adayı**. Ana sorunun cevabı olumsuz, ama önceden belirlendiği için olduğu gibi raporlanır. A+G − A katkısı ise erken evre temasına bağlanabilir.

## 2026-10-31 — Bağımsız inceleme ve duyarlılık analizleri

- Kullanıcının isteğiyle bağımsız bir inceleme ajanı projeyi baştan inceledi. Ajan salt okunur çalıştı: dosya değiştirmedi, röntgen ve ham veri açmadı, test kümesini kullanmadı.
- **Sonuç:** "düzeltmelerle raporlanabilir". Kritik bulgu yok; 4 önemli ve 10 küçük bulgu var.
  - Gerçek veride hasta sızıntısı bulunmadı.
  - Test kümesi bir kez kullanılmış.
  - Rapordaki bütün ana sayılar kayıtlı çıktılardan aynen yeniden üretildi.
- Ek analizler `scripts/18_review_sensitivity_val.py` ile **yalnızca train ve val** üzerinde yapıldı (`reports/review_sensitivity_val.md`). Test kümesi okunmadı.

**Önemli 1 — G'nin gömme bileşenleri train ile val/test arasında aynı anlamı taşımıyor.**
- Train G'si 5 ayrı kat modelinden, val/test G'si tam modelden geliyor; ayrı eğitilmiş ağların iç temsilleri aynı uzayda değil.
- Train'de 10 bileşen, dizin hangi kat modelinden geldiğini %91,9 doğrulukla ele veriyor. Bileşenlerden 4, 6, 7, 8 ve 10'un varyansının %28–58'i kat modelinden kaynaklanıyor; 1 ve 2 tutarlı.
- **Val duyarlılığı:** G yalnızca 18 mm sütunuyla kurulduğunda (tasarım 13.2'nin izin verdiği değişken) B+Gmm − B ΔAUC −0,000 [−0,007; 0,006]. Tam G ile val farkı +0,000.
- Ana sorunun cevabı bu tutarsızlıktan kaynaklanmıyor görünüyor. Parça 2 raporunun sınırlılıklar bölümüne sayılarıyla eklendi.

**Önemli 2 — Makalenin Algoritma 3, satır 7–10 kuralı bizim uygulamada eksikti.**
- Kural, tibia kenarı için daha uzaktaki geçerli kenarın seçilmesi (makalenin Şekil 6'daki çift kenar durumu).
- Kural, `farther_tibia` seçeneği olarak eklendi. Varsayılan olarak kapalı; böylece raporlanan v2 çalıştırması aynen yeniden üretilebiliyor (914/914 val dizinde aynı sonuç).
- **Val'de (100 mm / 224 px):**
  - MAE 1,178 → 1,004 mm, sapma −0,99 → −0,76 mm; kapsam aynı (%82,3).
  - CNN aynı dizlerde 0,175 mm.
  - Geleneksel yöntemin sabit sapması val'de val'e uydurularak giderilirse MAE 0,78 mm (kuralla 0,70); doğrusal kalibrasyonla 0,73 (kuralla 0,66).
- Karar değişmiyor, ama farkın bir bölümü kalibrasyon eksikliğinden ve bu eksik kuraldan geliyor.
- Düzeltilmiş kuralla test ölçümü, testin ikinci kez kullanılması anlamına geleceği için kullanıcı kararına bırakıldı.

**Önemli 3 — Parça 1 raporunda yorum sınırları yoktu.** 2026-10-30 kaydında "(rapora)" diye işaretlenen sınırlar, Önemli 2'nin bulgularıyla birlikte rapora eklendi.

**Önemli 4 — B'deki baseline uzman okumaları büyük olasılıkla diğer ziyaretlerin filmleri görülerek yapıldı.**
- V00 kaydındaki `incstps` alanı ziyaretler arası bir karşılaştırmadır ve train+val dizlerinin %45'inde 1. Bu dizlerde olay oranı 0,28, diğerlerinde 0,23.
- Bu durum B'nin lehine olabilir. OAI belgelerinden ayrıca doğrulanmalı. Parça 2 sınırlılıklarına eklendi.

**Ek bulgu — cihaz değişimi.**
- V00 → V06 arasında piksel boyutu (`impixsz`) A, B, C ve E merkezlerinde neredeyse bütün dizlerde, D'de %37'sinde değişti.
- En küçük ortalama kayıp D'de (−0,28 mm; diğerleri −0,38 … −0,51 mm). Değişimin bir kısmı cihaz farkı olabilir.
- Merkez dört setin hepsinde özellik olduğu için bu etki setler arasında eşit dağılır. Sınırlılıklara eklendi.

**Dikkat — A+G − A.** Bu katkı testte anlamlı (+0,079), val'de küçük ve anlamsız (+0,015 [−0,030; 0,058]). Bu yan bulgu dikkatle yorumlanmalı.

**Raporların yeniden üretilmesi.** Parça 1 ve Parça 2 raporları (betik 15 ve 17) sınırlılık bölümleriyle yeniden üretildi.
- Hesaplar tohumlu olduğu için sayılar aynı kaldı.
- Eski hâller `reports/archive/pre_review_2026-10-31/` ve `data/processed/archive/part2_test_predictions_pre_review.csv` altında.


## 2026-11-01 — Takip deneyi için 4. yıl röntgenlerinin seçimi ve indirilmesi

- **Paket:** Kullanıcı NDA'daki paylaşılan `OAI48MonthImages` paketini (1229004) hesabına ekledi → kişisel paket **1251256** (759 GB, 136.410 dosya; son kullanım 12/31/2026).
- **Kayıt tablosu:** Paketin `image03.txt` tablosu indirildi (`data/raw/nda_package_1251256_metadata/`, 68.202 satır, hepsi V06). Bu tabloda 3.700 bilateral PA diz röntgeni var, her hastada bir tane.
- **Seçim (`scripts/19_build_v06_xray_manifest.py`):** Parça 2 kohortundaki **2.826 hastanın hepsinin** 4. yıl bilateral PA röntgeni bulundu. Her görüntünün `accession_number` değeri, uzmanın V06 JSW okumasındaki (proje 16) `barcode` ile birebir eşleşiyor. Yani indirilen görüntü, uzmanların 4. yıl ölçümünü yaptığı görüntünün kendisi. Kohortun 4.881 dizi kapsandı. Hastaların gruplara dağılımı: train 2.000, val 414, test 412.
- **Boyut:** 2.542 arşivin listelenen boyutu 16,67 GB. 284 arşiv manifestte "1" bayt görünüyor; başlangıç paketindeki gibi bunun bir meta veri hatası olduğu düşünülüyor. Tahmini toplam **~18,5 GB**; kullanıcının onayladığı 28 GB'ın altında.
- **İndirme:** 2026-11-01 12:52'de `scripts/02_download_xrays.sh` ile başladı (16 iş parçacığı, en fazla 4 deneme, `caffeinate`). Betiğe paket numarası için isteğe bağlı 4. argüman eklendi; varsayılan 1251006 olduğu için eski kullanım değişmedi. Arşivler `data/raw/nda_xray_archives/image03/48m/` altına iniyor. Doğrulama (`scripts/03_verify_archives.py` tarzı) indirme bitince yapılacak.
- Bu görüntüler yalnızca takip deneyinde kullanılacak. Parça 2'nin tahmin modellerine girdi olarak verilmeyecek.
- **Sonuç:** İndirme 13:32'de bitti: **2.826/2.826 arşiv, 17 GB, 0 hata**, tek denemede.
- **Doğrulama:** `scripts/03_verify_archives.py --visit V06` ile **2.826/2.826 arşiv sağlam** (`data/manifests/xray_archive_verification_v06.csv`). Kontroller:
  - gzip/tar bütünlüğü;
  - her arşivde tek DICOM;
  - DICOM `PatientID` = OAI kimliği ve `AccessionNumber` = uzman okumasının barkodu;
  - seri açıklaması "Bilateral PA Fixed Flexion Knee", vücut bölgesi KNEE;
  - piksel verisi okunabiliyor.
  - Listelenen boyutla eşleşen 2.542; manifestte "1" görünen 284 arşivin de gerçek boyutlu ve sağlam olduğu doğrulandı.
  - DICOM'lar `data/interim/xray_dicom_v06/` altına çıkarıldı (28 GB); orijinal arşivlere dokunulmadı.
- **Cihaz değişimi doğrulandı:** 4. yılda modalite dağılımı CR 1.882, DX 867, RG 77. Üretici dağılımı: GE Healthcare 851, FUJIFILM Corporation 793, AGFA 451, Swissray 426, Siemens 186, FUJI PHOTO FILM 42. Başlangıçta GE, Siemens ve "FUJIFILM Corporation" adlı cihaz yoktu. CNN bu cihazların hiçbirini eğitimde görmedi; takip deneyi aynı zamanda görülmemiş cihazlara dayanıklılık sınavı olacak. Piksel aralığı 0,10–0,20 mm (medyan 0,194).


## 2026-11-01 — Literatür taraması: benzer çalışmalar (web araması; tam metinler okunmadı)

Kaynakların çoğu yalnızca özet ve haber metinlerinden okundu. PMC sayfaları otomatik erişimi engelledi. Aşağıdakiler tam metinle doğrulanmadan kesin karşılaştırma için kullanılmamalı.

- **Parça 2'nin görevi daha önce aynı veride yapılmış.** Guan ve ark., *Osteoarthritis and Cartilage* 2020;28:428–437:
  - OAI baseline röntgenlerinden, 48 ayda ≥ 0,7 mm medial JSW kaybını (FNIH tanımı) tahmin ediyor. Tahmin edilen şey bizim Parça 2'deki hedefin aynısı.
  - Veri: 1.400 eğitim ve 400 test dizi; ilerleyen ve ilerlemeyen dizler katmanlı olarak rastgele bölünmüş. Hasta düzeyinde bölünüp bölünmediği ve kohortun dengeli seçilip seçilmediği okunamadı.
  - Test AUC: geleneksel model (demografik + KL, tibiofemoral açı, baseline minimum medial JSW) 0,660; uçtan uca derin öğrenme (yalnızca röntgen) 0,799; birleşik model 0,863. Birleşik model ikisinden de anlamlı ölçüde iyi.
  - Bizim sonuçla fark: Bizde B+G ≈ B çıktı. Bizim G, mm ölçmek için eğitilmiş CNN'den geliyor; Guan'ın CNN'i doğrudan ilerleme etiketiyle eğitilmiş. Ayrıca bizim B çok daha zengin uzman okumaları içeriyor (bizim B 0,731; onların geleneksel modeli 0,660). Kohort seçimi ve test boyutu da farklı.
- **Röntgenden derin öğrenmeyle JSW ölçümü daha önce yapılmış**, ama farklı yollarla:
  - Cheung ve ark., *Biology* 2021: segmentasyon (ResU-Net), sonra JSW. Radyolog minimum JSW'siyle uyum 0,78. Çoklu JSW'nin 48 aylık ilerleme tahmini AUC 0,621, minimum JSW'ninki 0,554.
  - MediAI-OA, *BMC Musculoskelet Disord* 2023.
  - Mayo Clinic, *J Arthroplasty* 2025: segmentasyon + bilgisayarlı görü.
  - Guo ve ark., *QIMS* 2025: TransUNet ile JSW ölçümü + XGBoost ile 6 yıllık JSW değişimi tahmini, 1.947 OAI dizi.
  - Bizim yöntem farklı: CNN 17 OAI JSW değerini doğrudan mm olarak tahmin ediyor. Makalenin (Helaly 2025) kural tabanlı hattıyla aynı test dizlerinde kafa kafaya karşılaştırma bulunamadı.
- **Tiulpin ve ark., *Sci Rep* 2019:** KL ilerlemesi tahmini (JSW değil). CNN + gradyan artırma ile klinik veri birleştirilmiş. Bağımsız test kümesi (MOST, 3.918 diz) AUC 0,79; lojistik regresyon 0,75.
- **Takip (değişim ölçümü):** Derin öğrenmeli bir JSW ölçüm aracının, uzmanların ölçtüğü 48 aylık **değişimle** uyumunu (değişime duyarlılık, ilerleme yakalama) raporlayan bir çalışma bulunamadı. Guo 2025 takip görüntülerinde de JSW ölçüyor; değişim uyumunu raporlayıp raporlamadığı okunamadı. "Bulunamadı" demek "yok" demek değil; tam metin taraması gerekir.
- **Sonuç:** Parça 2'nin görevi yeni değil. Bizim katkımız "zengin uzman okumalarının ötesinde ek bilgi" sorusu, tüm kohortta hasta düzeyinde dürüst değerlendirme ve takip deneyi olabilir. Tahmin başarısını artırmada en güçlü emsal, ilerleme etiketiyle uçtan uca eğitilen CNN'ler (Guan 2020, Tiulpin 2019).


## 2026-11-01 — Takip deneyi: uygulama (plan `docs/plans/2026-11-01-takip-deneyi.md`)

- **Görev 1 — ziyaret yolları ve 4. yıl kırpıntıları:**
  - `kneeoa/visits.py`, V00 ve V06 dosya yollarını tek yerde topluyor.
  - `03`, `05`, `08`, `09` ve `10` numaralı betiklere `--visit` seçeneği eklendi.
  - V00 için gerileme kontrolü: `08 --visit V00` çalıştırıldıktan sonra `knee_crops_v00.csv` bit bit aynı kaldı. Yedeği `data/processed/archive/knee_crops_v00_pre_takip.csv`.
  - `scripts/20_build_images_v06.py`: 2.826 görüntü, her hastada bir tane.
  - Kırpma: **5.652 diz**, algoritma parametreleri değiştirilmedi. Otomatik işaretli 127 diz (%2,2): düşük eklem skoru 57, görüntü dışına taşma 45, iki diz farklı yükseklikte 28.
  - 77 görüntüde (hepsi RG, film taraması) üretici bilgisi yok; başlangıçta da 397 görüntüde yoktu. Gruplamada "unknown" olarak sayılıyor.
- **Görev 3 — değişim analizi fonksiyonları:** `kneeoa/takip.py`, 6 test.
  - Fonksiyonlar: ziyarete göre ölçek çevirme, V00'daki modelin korunması, değişim uyumu, SRM, ilerleme yakalama, eksiksiz satırlarda kafa kafaya bootstrap ve ön kayıttaki üç yorum cümlesi.
  - Test takımı 66/66.
- **Görev 2 — 4. yılda taraf ve kırpma kontrolü (görsel, etiketsiz):**
  - **Taraf:** 8 cihaz/modalite grubunun her birinden 3 görüntü, toplam 24 (`reports/side_qc_v06/`). Hepsinde "R" ya da "RIGHT" işareti görüntünün sol yarısında ve/veya "L" ya da "LEFT" işareti sağ yarısında. Ters yerleşim yok; kural yeni cihazlarda da (GE DX, FUJIFILM DX, Siemens) geçerli.
  - **Kırpma:** Otomatik işaretli 127 kırpıntının hepsi ve 7 üretici grubunun her birinden 32 rastgele kırpıntı (224) incelendi (`reports/crop_qc_v06/`).
    - Rastgele örneklemde eklemi yanlış yerde bulan **0** kırpıntı var. "Hatalı" sayılan 3 kırpıntı protezli diz (2 total, 1 dış yarım protez); üçü de kohortta değil.
    - İşaretlilerin 13'ü hatalı: 7'sinde görüntünün alt sınırı ya da baldır kırpılmış, 6'sında metal çivi/plak/vida yüzünden eklem kırpıntının ortasında değil.
    - Kural: protez = kullanılamaz. Eklem ortadaysa vida ve çivi ucu kabul edildi.
  - **Analizden çıkan:** Kohortun 4.881 dizinden **10** diz (9 train, 1 test), 4. yıl kırpıntısı kullanılamadığı için.
- **Görev 4 — iki ziyaretin ölçümü** (`scripts/21_takip_measure.py`, `data/processed/takip_measurements.csv`):
  - CNN, 4. yıl kırpıntılarını V00'daki modelle ölçtü (kat 0–4 ve tam model), toplam yaklaşık 2 dakika. Kodda kontrol ediliyor: train dizlerinin hepsi kendi kat modeliyle, val ve test dizlerinin hepsi tam modelle ölçüldü.
  - **Etiketsiz güvenlik kapısı:** V06 üreticisine göre medyan |CNN V06 − CNN V00| (medial, kırpıntı ölçeği): AGFA 0,36; FUJI PHOTO FILM 0,39; FUJIFILM Corporation 0,31; GE 0,43; Siemens 0,39; Swissray 0,35; film taraması 0,39 mm. Hepsi 1 mm sınırının altında; ters yerleşim ya da bozuk kırpma belirtisi yok.
  - Geleneksel yöntem: Parça 1'deki `gap_benchmark` yeniden üretildi (4,614 mm). İki ziyaret × iki kural ölçüldü.
  - **Kapsam:** iki ziyarette kullanılabilir kırpıntı 4.871 diz; CNN 4.871'inin hepsini ölçtü; geleneksel yöntem iki ziyarette de ölçebildiği 3.438 diz (%70,6; Alg. 3 kuralıyla da v2 ile de aynı). Ölçek bilgisi eksik diz yok.
  - Bu adımda uzman değerleri kullanılmadı.
- **Görev 5 — değerlendirme** (`scripts/22_takip_evaluate.py`, `reports/takip_change.md`, `reports/figures/takip_*.png`). Betik, ölçümler görülmeden yazıldı.
  - **Birincil sonuç (ön kayıt §9):** Ana küme (val + test), üç yöntemin de iki ziyarette ölçtüğü **1.014 diz** (679 hasta). MAE_Δ(CNN) − MAE_Δ(geleneksel, Alg. 3) = **−0,628 mm**, %95 GA [−0,682; −0,574]. **Yorum: "CNN, eklem boşluğu değişimini geleneksel yöntemden daha doğru ölçüyor."**

| Ana küme, 1.014 diz | MAE_Δ (mm) | Sapma | CCC_Δ | SRM | İlerleme AUC | Duyarlılık | Özgüllük |
|---|---|---|---|---|---|---|---|
| CNN | **0,198** | +0,008 | **0,922** | −0,442 | **0,952** | 0,76 | 0,97 |
| Geleneksel (Alg. 3) | 0,825 | +0,206 | 0,248 | −0,097 | 0,646 | 0,51 | 0,78 |
| Geleneksel (v2) | 0,883 | +0,151 | 0,196 | −0,141 | 0,611 | 0,48 | 0,74 |
| Uzman (referans) | — | — | — | −0,446 | — | — | — |

  - **İkincil sonuçlar:**
    - CNN − v2: −0,685 mm [−0,741; −0,633].
    - AUC farkı (CNN − Alg. 3): +0,306 [+0,255; +0,357].
    - CNN'in değişime duyarlılığı (SRM −0,44) uzmanınkine (−0,45) neredeyse eşit; geleneksel yöntemin değişime duyarlılığı çok düşük (−0,10).
  - **Görülmemiş cihazlar:** CNN'in V06 tek seferlik hatası görülmüş üreticilerde 0,206 mm, görülmemiş üreticilerde (GE, Siemens, FUJIFILM Corporation) 0,195 mm; CCC ikisinde de 0,97. Yeni cihazlarda bozulma yok.
  - **Alt gruplar:** CNN'in MAE_Δ değeri bütün alt gruplarda 0,18–0,22 mm, geleneksel yöntemin 0,70–0,97 mm (KL 0–1 / ≥ 2, `incstps` 0 / 1, görülmüş / görülmemiş cihaz).
  - **Destekleyici küme (train, kat modelleri, 2.424 diz):** CNN MAE_Δ 0,229, CCC 0,90, AUC 0,945; geleneksel (Alg. 3) 0,811 / 0,29 / 0,685. Bulgu tekrarlanıyor.
  - **Lateral (tanımlayıcı):** CNN MAE_Δ 0,281 mm, CCC 0,83; geleneksel 0,802 mm, CCC 0,26.
  - **Kapsam:** CNN ana kümede 1.428/1.429 dizi iki ziyarette ölçtü; geleneksel yöntem 1.014 dizi (%71).
  - **Yorum:**
    - CNN, iki röntgen arasındaki 4 yıllık değişimi uzmana çok yakın ölçüyor. Uzmanın "ilerledi" dediği dizlerin %76'sını yakalıyor, "ilerlemedi" dediklerinin %97'sini doğru ayırıyor.
    - Geleneksel yöntemin değişim ölçümündeki gelişigüzel hatası (BA aralığı yaklaşık ±2,3 mm), aranan 0,7 mm'lik değişimden büyük. 2026-10-31'deki öngörü burada ölçülerek doğrulandı.
    - Sınırlılıklar raporda: uzmanın değişimi de gürültülü; cihaz değişimi; OAI içi.
  - Makale önerisi: **Ana bulgu adayı.** Hocanın istediği "geleneksel yöntem ve bizim yöntemimiz" karşılaştırmasının ikinci ayağı. Literatür taramasında (2026-11-01) benzeri bulunamadı.


## 2026-11-01 — "Emin değilim" diyebilen CNN: güvensizlik skoru

- **Ön kayıt:** `docs/design/2026-11-01-guvenilirlik-skoru-tasarim.md`, 6 modelin val/test ölçümleri görülmeden yazıldı.
- **Betikler:** `scripts/24_reliability_measure.py` (6 model × val/test, V00 1.845 diz ve V06 1.428 diz, yaklaşık 4 dakika) ve `scripts/25_reliability_evaluate.py`. Rapor: `reports/guvenilirlik_skoru.md`.
- **Kontrol:** Tam modelin yeniden hesaplanan V00 tahminleri kayıtlı tahminlerle birebir aynı (en büyük fark 0).
- **Yöntem:**
  - Güvensizlik skoru u = 6 modelin (tam model ve kat 0–4) medial minimum JSW tahminlerinin standart sapması.
  - Eşik τ = **0,371 mm**: val'deki etiketli dizlerin u değerlerinin %95'lik dilimi. Yeniden eğitim yok; raporlanan ölçüm hâlâ tam modelin ölçümü.
- **Birincil sonuç (test, V00, 905 diz):**
  - İşaretli 39 diz (%4,3): MAE **0,514 mm**. İşaretsiz 866 diz: MAE **0,170 mm**.
  - Fark **+0,344 mm**, %95 GA [+0,194; +0,512]. **Yorum: "Güvensizlik skoru, CNN'in hatalı ölçümlerini ayırt ediyor."**
- **İkincil sonuçlar:**
  - **Kemik kemiğe dizler:** 7 dizin 6'sı işaretlendi; bunların u değeri test dağılımının %97–99'luk diliminde. Bu dizlerde tam modelin hatası ortalama 1,11 mm.
  - **Büyük hatayı yakalama:** u'nun büyük hatayı (> 0,5 mm) ayırt etme AUC'si 0,754.
  - **Risk–kapsam:** En güvensiz %5 uzmana bırakılınca kalan dizlerde MAE 0,185 → 0,168 mm; %20 bırakılınca 0,155 mm.
  - **4. yıl görüntüleri:** %5,5'i işaretlendi (görülmüş cihazlarda %4,8, görülmemiş cihazlarda %5,8). İşaretli 0,567 mm, işaretsiz 0,178 mm; fark +0,389 mm [+0,295; +0,489]. Bulgu yeni bir ziyarette ve yeni cihazlarda tekrarlanıyor.
  - **Topluluk:** 6 modelin ortalaması test MAE 0,178 mm, tam model 0,185 mm (tanımlayıcı).
- **Dürüst sınır:**
  - u ile hata arasındaki genel sıra korelasyonu zayıf (Spearman 0,21). Skor her dizin hatasını ince ince sıralamıyor; asıl **büyük hataların bir kısmını** yakalıyor.
  - u'su düşük olduğu hâlde 1 mm'den fazla yanılan birkaç diz var. Skor bir güvenlik ağı; kusursuz değil.
- **Büyük hataların yakalanması** (2026-11-01, kullanıcının sorusu üzerine **sonradan eklenen tanımlayıcı analiz**; eşik τ ve yorum değişmedi; raporda yeni bölüm):
  - τ ile işaretlenen 39 diz, e > 0,5 mm olan 64 dizin **15'ini** (aynı sayıda dizi kurayla seçmek ~2,8 yakalardı) ve e > 1 mm olan 11 dizin **7'sini** (kurayla ~0,5) yakalıyor.
  - İşaretlilerin %38,5'i büyük hatalı (bütün test dizlerinde %7,1). İşaretlilerin 15'inde hata 0,2 mm'den az (gereksiz uyarı).
  - Kontenjan büyüdükçe yakalanan artıyor: en güvensiz %20 → 64'ün 36'sı; %50 → 52'si. e > 1 mm olup işaretlenmeyen 4 dizin u'su sıradan dizler kadar (0,12–0,26 mm; test medyanı 0,17): 6 model aynı yanlış değerde birleşiyor.
  - Rapor betiği proje ortamıyla (`.venv`) yeniden çalıştırıldı: önceki bütün satırlar ve iki grafik birebir aynı. Önceki hâli `reports/archive/pre_yakalama_2026-11-01/`.
- Makale önerisi: **Ana bulgu adayı (yöntem katkısı).**
  - Kural tabanlı yöntem yalnızca "ölçemedim" diyebiliyor.
  - CNN yeniden eğitilmeden "ölçtüm ama emin değilim" diyebiliyor ve böylece en kötü ölçümlerin önemli bir kısmını (örneğin kemik kemiğe dizler) uzmana yönlendirebiliyor.

## 2026-11-01 — Erken ilerleme deneyi için 12. ay röntgenlerinin seçimi ve indirilmesi

- **Paket:** Kullanıcı NDA'daki paylaşılan `OAI12MonthImages` paketini (1228998) hesabına ekledi → kişisel paket **1251260**. Paketin `image03.txt` tablosu `downloadcmd --file-regex 'image03\.txt$'` ile indirildi (`data/raw/nda_package_1251260_metadata/`, 64.932 satır, hepsi V01). Tabloda 4.217 bilateral PA diz röntgeni var, her hastada bir tane.
- **Seçim:** `scripts/19_build_v06_xray_manifest.py` betiğine `--visit V01` eklendi; varsayılan V06. V06 çıktıları yeniden üretildi ve birebir aynı çıktı.
  - V01'de her kohort hastasının görüntüsü olması zorunlu değil; görüntüsü olmayanlar sayılıyor.
  - Parça 2 kohortundaki 2.826 hastanın **2.699'unun** 12. ay bilateral PA röntgeni var (train 1.913, val 393, test 393). Her görüntünün `accession_number` değeri, uzmanın V01 okumasındaki (proje 16) `barcode` ile eşleşiyor. 127 hastanın 12. ay görüntüsü yok.
  - Kohortta uzmanın 12. ay okuması olan hasta sayısı 2.702.
  - `kneeoa/visits.py`'ye V01 yolları eklendi (test önce kırmızı, sonra yeşil). V01 çıktıları başka bir ziyaretin yoluna yazmıyor.
- **Cihazlar:** 12. ay görüntülerinin üreticileri başlangıçtakilerle aynı: Agfa-Gevaert AG 833, AGFA 663, LS100 601, Swissray 383, FUJI PHOTO FILM 195, üretici bilgisi yok 24. Yeni cihaz yok.
- **Boyut:** 2.513 arşivin listelenen boyutu 23,79 GB; 186 arşiv manifestte "1" bayt görünüyor. Tahmini toplam **~25,5 GB**; kullanıcının onayladığı 28 GB'ın altında.
- **İndirme:** 2026-11-01 19:05'te `scripts/02_download_xrays.sh data/manifests/links_v01_bpa_cohort.txt 4 16 1251260` ile başladı (`nohup`, `caffeinate`). Arşivler `data/raw/nda_xray_archives/image03/12m/` altına iniyor.
- Bu görüntüler yalnızca erken ilerleme deneyinde kullanılacak. CNN bu görüntülerle eğitilmeyecek.

## 2026-11-01 — Erken ilerleme deneyi: uygulama (plan `docs/plans/2026-11-01-erken-ilerleme.md`)

- **Görev 1 — saf fonksiyonlar** (`kneeoa/erken.py`, `tests/test_erken.py`; testler önce kırmızı, sonra yeşil):
  - uzmanın tek ziyaret okuması (proje 16, ölçülemeyenler hariç);
  - 12–48 ve 24–48 ay sonuçları: fark 3 ondalığa yuvarlanır, −0,7 mm sınırı dahil; sonucu eksik diz "olay değil" sayılmaz;
  - 0–12 ay değişimleri (CNN, geleneksel, uzman), her ziyaret kendi ölçek oranıyla;
  - tahmin kümesi (12. ay okuması ve CNN değişimi olan dizler);
  - ön kayıttaki üç karar cümlesi.

- **Görev 2 — veri betiklerine V01:** 03, 05, 08, 09, 10 `--visit V01` kabul ediyor; 09'un üretici başına 32 rastgele kırpıntı kuralı V01'e de uygulanıyor; 10'un rapor başlığı "12. ay (V01)". 20 `--visit` kazandı (varsayılan V06); V06 görüntü tablosu yeniden üretildi ve birebir aynı çıktı. `02` betiğinin kullanım notu, betik çalışırken değiştirilmedi (zsh çalışan betiği satır satır okur); indirme bitince eklenecek.

- **Görev 3 — 12. ay arşivleri, kırpıntılar ve görsel kontrol:**
  - İndirme 23:40'ta bitti: **2.699/2.699 arşiv, 24 GB, 0 hata**, tek denemede.
  - Doğrulama (`03 --visit V01`): **2.699/2.699 `ok`**. DICOM'lar `data/interim/xray_dicom_v01/` altına çıkarıldı.
  - Görüntü tablosu (`20 --visit V01`): 2.699 görüntü. Cihazlar: Agfa-Gevaert AG 833, AGFA 663, LS100 601 (RG), Swissray 383, FUJI 195, üretici bilgisi yok 24 (RG).
  - Kırpıntılar (`08 --visit V01`): 5.398 diz; 103'ü otomatik işaretli (düşük eklem skoru 54, görüntü dışına taşma 28, dizler farklı yükseklikte 26, kenar izi 4).
  - **Taraf kontrolü** (`05`, her üretici/modaliteden 3 görüntü, 18 görüntü): hepsinde sağ diz görüntünün sol yarısında (R işareti sol yarıda ya da L işareti sağ yarıda). Kural bütün 12. ay cihazlarında geçerli.
  - **Kırpma kontrolü** (`09`/`10`, görsel, 320 piksel önizleme; belirsizler büyütülerek):
    - üretici başına 32 rastgele işaretsiz kırpıntı (192): kesim hatası **0**; 3'ü total diz protezi (kural gereği `crop_ok = 0`);
    - işaretli 103 kırpıntı: 14'ü yanlış bölge (eklem kırpıntıda değil; ikisi femurda plak/vida), 89'u doğru.
  - Sonuç: **5.381/5.398** kırpıntı kullanılabilir.

- **Görev 4 — ölçümler** (`scripts/26_erken_measure.py` → `data/processed/erken_measurements.csv`):
  - Her diz 12. ayda başlangıçtaki modelle ölçüldü (train: kendi kat modeli, val/test: tam model); sızıntı denetimi geçti.
  - **Etiketsiz kapı geçti:** üreticiye göre ortanca |CNN 12. ay − CNN başlangıç| 0,19–0,28 mm (eşik 1,0 mm).
  - 12. ay ölçek oranı (impixsz / piksel aralığı): Swissray 1,116, diğer bütün cihazlar 1,000 (başlangıçtaki gibi).
  - Kapsam: 4.881 kohort dizinin 4.647'sinde iki ziyarette de kullanılabilir kırpıntı ve CNN ölçümü var; geleneksel yöntem 3.530 dizde iki ziyareti de ölçebildi. Ölçek girdisi eksik diz yok.
  - Geleneksel referans boşluk 4,614 mm (Parça 1 ve takiple aynı).

- **Görev 5 — değerlendirme ve rapor** (`scripts/27_erken_evaluate.py` → `reports/erken_ilerleme.md`, `reports/figures/erken_roc.png`, `erken_degisim_dagilim.png`):
  - Tahmin kümesi 4.620 diz (2.685 hasta); test 683 diz, 131 olay (12–48 ay ilerleme oranı %19,2).
  - **Birincil sonuç:** test AUC(B) 0,641 → AUC(B + ΔC) 0,704; fark **+0,063** [+0,016; +0,115]. **Karar (ön kayıttaki cümle): "CNN'in ilk yıl ölçtüğü değişim, sonraki 3 yıldaki ilerlemenin tahminine, başlangıçta bilinenlerin ötesinde katkı sağlıyor."**
  - Uzmanın ilk yıl değişimiyle: B + ΔE 0,725 (+0,084 [+0,031; +0,140]); B + ΔC − B + ΔE = −0,022 [−0,050; +0,005].
  - Tamamen otomatik yol: A+G 0,596 → A+G + ΔC 0,675 (+0,079 [+0,030; +0,132]).
  - Geleneksel yöntem (alt küme, 528 test dizi): B + ΔT − B = −0,022 [−0,063; +0,016]; B + ΔC − B + ΔT = +0,104 [+0,042; +0,171].
  - **Yedek sonuç (24–48, adil kıyas):** B + ΔC − B = +0,000 [−0,002; +0,002]; B + ΔE − B = +0,018 [−0,053; +0,090]. **Katkı yok.**
  - **İlk yıl değişiminin ölçümü** (val + test, uzmana karşı): CNN MAE_Δ 0,193 mm, CCC_Δ 0,864, SRM −0,076 (uzman aynı dizlerde −0,079); geleneksel MAE_Δ 0,767, CCC_Δ 0,130, SRM −0,005. Kafa kafaya (1.049 diz): **−0,579 mm** [−0,629; −0,532]. 12. ay tek ölçüm: CNN MAE 0,183 / CCC 0,977, geleneksel 0,985 / 0,481.
- **Sonradan yön analizi ve düzeltme (2026-11-02, dürüstlük notu):**
  - 24–48'de katkının sıfır çıkması üzerine ilişkinin yönüne bakıldı (ön kayıtta yoktu; raporda "sonradan eklenen tanımlayıcı analiz" olarak etiketli).
  - 12. ay okumasını paylaşan aralıklarda ilişki **ters yönde**: Spearman(ΔC, 12–24 Δ) −0,19, (ΔC, 12–48 Δ) −0,16 (test). Paylaşmayan aralıkta zayıf ve doğru yönde: (ΔC, 24–48 Δ) +0,06.
  - Test ΔC üçte birlerinde 12–48 olay oranı U biçiminde: en çok daralan %19,3, orta %13,2, **en az daralan / genişleyen %25,0**. 12. ayda genişlemiş görünen dizler sonra en çok "daralıyor". Bu, ortak 12. ay görüntüsünden doğan **ortalamaya dönüş yanılsaması**.
  - **Ön kayıttaki hata:** Bu yanlılığın birincil sonucu "küçük göstereceği" (temkinli olduğu) yazılmıştı. Bu yanlıştı; AUC ters yönlü ilişkiyi de katkı sayar. Tasarım belgesine tarihli düzeltme notu eklendi, ilk metin silinmedi.
  - **Sonuç yorumu:** Ön kayıttaki ölçüt teknik olarak sağlandı, ama kazancın büyük olasılıkla büyük bölümü bu yanılsamadan geliyor. Adil kıyasta (24–48) CNN'in ilk yıl değişimi başlangıçta bilinenlere bir şey katmıyor; uzmanınki de anlamlı katmıyor. **"12. ay ölçümüyle erken ilerleme tespiti" iddiası bu veride desteklenmiyor.** En çok daralan üçte birde 24–48 olay oranı daha yüksek (%16,4'e karşı %8,0), zayıf bir gerçek sinyal olabilir.
  - **Sağlam bulgu:** CNN, ortalama yalnızca −0,06 mm olan ilk yıl değişimini uzmanla yüksek uyumla ölçüyor (CCC_Δ 0,86, SRM uzmanla aynı). Geleneksel yöntem bu küçük değişimi göremiyor (CCC_Δ 0,13, SRM ≈ 0).
- **Makale önerisi:** İlk yıl değişiminin ölçümü → **destekleyici ana bulgu** (CNN ile geleneksel yöntem farkı çok büyük). Tahmin kısmı → **olumsuz/temkinli bulgu**, yöntemsel bir uyarı olarak yazılmalı: ortak takip görüntüsü sahte bir tahmin başarısı yaratabilir.


- **Görev 6 — son öz inceleme (iki deney):** Ayrı bir hakem çalıştırılmadı (kullanıcı kuralı: istemediği sürece alt ajan yok); inceleme kendi gözümle yapıldı. Bulunan önemli sorun: iki raporda karar cümlesinin yanında onu sınırlayan bulguya gönderme yoktu. İkisine de bir "Dikkat" satırı eklendi; birincil sayılar birebir aynı kaldı, testler 86/86. Ertelenen küçük konular: ΔT kapsamı takipteki başlangıç ölçümüne bağlı (V06'da kullanılamayan birkaç diz eksik); ölçüm tablosunda Bland–Altman sınırları yok; OAI profil konumlarının hangi tibia kenarından ölçüldüğü doğrulanmadı (raporlarda iç/dış denmedi); betik 09 ve 26'da pandas uyarıları.

## 2026-11-01 — Daralmanın yeri: eklem boyunca 4 yıllık değişim profili

- **Karar (kullanıcı, bilgisayar başında değilken):** "12. ay deneyini bitir, ardından daralmanın eklemin neresinde olduğu kısma geç, onu da bitir; bana bir şey sorma." İndirme saatler sürdüğü için bu deney, veri gerektirmediğinden indirme beklenirken yapıldı.
- **Ön kayıt:** `docs/design/2026-11-01-profil-daralma-tasarim.md`, profil değişimleri hesaplanmadan yazıldı. Yazmadan önce yalnızca kapsam sayıları görüldü.
- **Kod:** `kneeoa/profil.py`, `tests/test_profil.py` (5 test, önce kırmızı sonra yeşil; takım 86/86), `scripts/28_profil_evaluate.py`.
- **Soru:** CNN'in konum konum ölçtüğü 4 yıllık değişimler, her konuma CNN'in kendi ortalama değişimini veren tek bir sayıdan daha mı doğru? Bu kıyas yalnızca **şekli** sınar.
- **Birincil sonuç** (val + test, medial ilerleyen 331 diz, 261 hasta):
  - profil hatası 0,300 mm, tek ortalama hatası 0,320 mm;
  - fark **−0,020 mm** [−0,031; −0,010];
  - **Karar: "CNN, daralmanın medial eklem boyunca nerede olduğunu ölçebiliyor: konuma özgü değişimleri, tek bir ortalama değişimden daha doğru."**
- **Tanımlayıcı:**
  - Fark her kümede aynı yönde ve küçük: medial bütün dizler −0,024; ilerlemeyen −0,025; lateral ilerleyen (241 diz) −0,024 [−0,042; −0,006]; lateral bütün dizler −0,030; train (kat modelleri) −0,028.
  - En çok daralan konum: uzman ile CNN aynı konumu **%33,5** gösteriyor (şans düzeyi %17,8); en fazla bir konum farkla **%57,7** (şans %34,4).
  - Konum başına değişim uyumu: medialde CCC_Δ 0,85–0,95, lateralde 0,73–0,86.
- **Dürüst sınır — ortalama profil şekli:**
  - Medial ilerleyen dizlerde uzmanın ortalama daralması `jsw150`'dan `jsw300`'e doğru azalıyor (+0,265 mm).
  - CNN'de ise hafifçe artıyor (−0,100 mm). CNN `jsw250`–`jsw300`'de daralmayı uzmandan 0,16–0,33 mm fazla gösteriyor.
  - Lateral ilerleyen dizlerde CNN `ljsw800`–`ljsw900`'de daralmayı 0,11–0,19 mm az gösteriyor.
  - Yani CNN daralmanın yerine dair diz başına gerçek bilgi taşıyor (tek ortalamadan iyi, en çok daralan konumu şansın yaklaşık 2 katı sıklıkla buluyor). Ama değişim profili uzmanınkinden daha düz ve bazı konumlarda sistematik sapmalı. Kazanç küçük (~0,02 mm, ~%6).
  - Rapordaki "Ortalama değişim profili" tablosu ön kaydın ikincil 4. maddesinin sayısal hâli. Grafik görüldükten sonra rapora eklendi; yeni bir analiz değil.
- **Makale önerisi:** Destekleyici bulgu. Geleneksel yöntem profil ölçmüyor; CNN ölçüyor, ama şekil sapması açıkça yazılmalı.

## 2026-11-02 — Ek analizler: değişim güvensizliği, ağrı, KL/JSN, ısı haritaları

- **Karar (kullanıcı):** "2 hariç hepsini yapalım." Etiket verimliliği deneyi (2) yapılmadı; "koşullar eşit değil" sınırı Parça 1 raporunda duruyor.
- **Ön kayıt:** `docs/design/2026-11-02-ek-analizler-tasarim.md`, A, B ve C'nin sonuçları hesaplanmadan yazıldı.
- **A — değişim için "emin değilim" skoru** (`scripts/29_degisim_guvenilirlik.py`, `reports/degisim_guvenilirlik.md`):
  - 6 modelin 4 yıllık değişim üzerindeki anlaşmazlığı (u_Δ); eşik val'den τ = 0,334 mm.
  - Test: 35/717 diz işaretlendi (%4,9). Değişim hatası işaretlilerde **0,512 mm**, diğerlerinde **0,195 mm**; fark **+0,317 mm** [+0,200; +0,453].
  - **Karar: "Değişim güvensizlik skoru, CNN'in hatalı değişim ölçümlerini ayırt ediyor."**
  - Tanımlayıcı: Spearman(u_Δ, e_Δ) 0,345 (tek ölçümde 0,213); büyük hata (> 0,5 mm) AUC 0,755. İşaretlenen 35 dizde, 0,5 mm'den büyük 68 hatanın 17'si var (kurayla ~3,3); 1 mm'den büyük 9 hatanın 4'ü (kurayla ~0,4). En güvensiz %20 bırakılınca kalan dizlerde hata 0,210 → 0,168 mm. Tam modelin değişimi takip deneyiyle birebir aynı.
- **B — ağrıyla bağlantı** (`scripts/30_agri_baglanti.py`, `reports/agri_baglanti.md`):
  - val + test, iki yöntemin de ölçtüğü 1.012 diz: r_CNN 0,039, r_geleneksel −0,025, aynı dizlerde r_uzman 0,008. Fark **+0,064** [−0,012; +0,135].
  - **Karar: "Bu veride CNN'in ölçtüğü daralmanın ağrıyla daha güçlü ilişkili olduğu gösterilemedi."**
  - Tanımlayıcı: Üç yöntemde de ilişki çok zayıf (r ≈ 0,03–0,06; train'de de aynı), literatürle uyumlu. CNN uzmana benziyor: CNN'in ilerledi dediği dizlerde ağrı ortalama +0,23 arttı (uzmanınkinde +0,23); geleneksel yöntemin ilerledi dediği dizlerde −0,32. Kişi içi karşılaştırmada da ilişki zayıf.
- **D — ısı haritaları** (`scripts/33_isi_haritalari.py`, `reports/isi_haritalari.md`): Grad-CAM, önceden sabit 13 test dizi. Haritalar hemen her dizde medial eklem aralığında. En çok yanılınan 3 dizin 2'sinde pozisyonlama cetveli eklemin yanında ve ısı oraya taşıyor (yalnızca görsel gözlem).
- **C — makalenin kendi ölçütleriyle karşılaştırma** (`scripts/31_kl_jsn_measure.py`, `scripts/32_kl_jsn_evaluate.py`, `reports/kl_jsn_karsilastirma.md`):
  - Makalenin JSN yüzdesi (Denklem 2), araeklem osteofiti (Algoritma 6) ve KL kural tablosu (Tablo 4) makale metninden `kneeoa/traditional/kl.py`'ye yazıldı (testler önce kırmızı, sonra yeşil). İz çıkarma `trace_traditional` olarak ayrıldı; 15 Parça 1 test dizinde ölçümler birebir aynı.
  - Referanslar train KL 0 dizlerinden: medial JSW_min 3,483 / JSW_ort 4,671 mm; lateral 4,288 / 5,905 mm.
  - CNN tarafı: tam modelin özellikleri + 17 mm tahmini üzerinde lojistik regresyon (yeniden eğitim yok; C val'den).
  - **Birincil:** test, uzman KL 1–4, makale yönteminin derecelendirebildiği 661 diz (%81,5): doğruluk CNN **%62,3**, makale **%32,8**; fark **+29,5 puan** [+22,6; +35,8]. **Karar: "CNN tabanlı KL derecelemesi, makalenin kural tabanlı derecelemesinden daha doğru."**
  - **Dürüstlük notu:** Makale yöntemi neredeyse her dize KL 1 veriyor; bizim Algoritma 6 uygulamamız neredeyse hiç osteofit bulmuyor (KL 3'te bile ≥1 osteofit %3,6). İz, keskin tepeleri büyük olasılıkla yumuşatıyor. Bu yüzden birincil fark makalenin osteofit adımına adil değil. **Sonradan eklenen iyimser sınır:** osteofit şartı hep sağlanmış sayılırsa makale yöntemi %40,1; CNN yine +22,2 puan önde [+16,3; +28,0].
  - JSN sınıfı (referans = uzmanın mm'sinden aynı formül): CNN %88,4 (ağırlıklı kappa 0,884), makale %44,0 (0,285); kafa kafaya +45,7 puan [+41,7; +49,7]. OARSI medial JSN derecesiyle Spearman: CNN 0,650, makale 0,383. CNN'in %88,4'ü, makalenin kendi veri setinde bildirdiği %88'e denk.
  - CNN KL 0–4 sınıflandırıcısı bütün test dizlerinde %61,3 (OAI literatüründeki tipik düzeyde). Makalenin %72,27'si 450 seçilmiş görüntüde; doğrudan kıyaslanmaz.
- **Makale önerisi:** A → güvensizlik skorunun destekleyici uzantısı (değişimde daha da iyi çalışıyor). B → olumsuz/nötr, kısa paragraf: "CNN, ağrı ilişkisinde uzman gibi davranıyor; röntgen-ağrı ilişkisi zaten zayıf." C → hocanın makalesi için önemli: JSN sınıfında kesin üstünlük; KL'de üstünlük var ama osteofit adımının bizim uygulamamızla sınırlı olduğu açıkça yazılmalı. D → yöntem bölümüne şekil.

## 2026-11-02 — Merkez dışı doğrulama (5 OAI klinik merkezi)

- **Karar (kullanıcı):** Başka kurumların röntgenleriyle doğrulama sorusu üzerine merkez dışı doğrulamaya geçildi ("4'ü üzerinden eğitim, hiç görmemiş 1'i üzerinden test").
- **Ön kayıt:** `docs/design/2026-11-02-merkez-disi-dogrulama-tasarim.md`, modeller eğitilmeden yazıldı. Kabul edilebilir kayıp payı δ = 0,05 mm.
- **Kod:** `kneeoa/loco.py` + `tests/test_loco.py` (önce kırmızı, sonra yeşil), `scripts/34_merkez_disi_egitim.py` (5 model, 21:15–23:29), `scripts/35_merkez_disi_degerlendirme.py`.
- **Modeller:** Her merkez, kendi modelinin eğitimine ve erken durdurmasına hiç girmedi. Seçilen epoklar A 6, B 4, C 8, D 16, E 6 (tam modelde 19). Val MAE'leri 0,21–0,32 mm; Parça 1 kat modelleriyle benzer düzey.
- **Birincil sonuç** (Parça 1 test, 905 diz): tam model 0,185 mm, görmediği merkez modeli 0,259 mm; fark **+0,074 mm** [+0,058; +0,090]. **Karar: "CNN, eğitimde görmediği merkezlerde anlamlı ölçüde daha kötü ölçüyor (kayıp 0,05 mm'den fazla)."**
- **Yorum için kritik ikincil sonuç:** Fark-içinde-fark (görmediği merkez − gördüğü merkezler, aynı modeller) **+0,003 mm** [−0,010; +0,016]. Merkez dışı modeller gördükleri merkezlerde de aynı ölçüde kötü; kayıp merkezi görmemekten değil, daha az veriyle eğitilip daha erken duran modellerden geliyor.
- **Merkez başına fark-içinde-fark** (sonradan eklenen döküm): A +0,027 [−0,002; +0,059], **B +0,084 [+0,050; +0,121]**, C −0,038, D −0,022, E −0,020. Merkeze özgü belirgin kayıp yalnızca B'de. B'nin röntgenlerinin çoğu film taraması (LS100 510, üreticisi bilinmeyen 230); bu tür, diğer merkezlerde az (E'de 148 LS100).
- **Makaleyle kıyas:** Görmediği merkez modeli bile geleneksel yöntemden çok iyi: 0,246'ya karşı 1,007 mm; fark −0,761 mm [−0,826; −0,696]. CCC 0,959.
- **Sonuç yorumu:** Ön kayıttaki ölçüt sağlanmadı. Ama ikincil analiz, CNN'in yeni bir OAI merkezine genelde iyi taşındığını; kaybın esas olarak daha zayıf eğitilmiş modellerden geldiğini gösteriyor. Tek istisna, farklı görüntü türü (film taraması) kullanan B merkezi (~0,08 mm). Takip deneyinde CNN, görmediği dijital cihazlarda (GE, Siemens) kayıp göstermemişti. Gerçek dış veri (başka protokol, başka hastane) hâlâ sınanmadı.
- **Makale önerisi:** Genellenebilirlik bölümü: "Merkez dışı doğrulamada önceden belirlenen 0,05 mm payı aşıldı; ancak kayıp merkezden çok eğitim verisinin azalmasından kaynaklandı; film taramalı merkezde ~0,08 mm merkeze özgü kayıp; her durumda makale yönteminden ~0,76 mm daha doğru."

---

## Açık kararlar

- Eklem boşluğu (mm) ölçümü ve 4 yıllık daralma tahmini için tasarım belgesi: `docs/design/2026-10-30-jsw-mm-ve-prognoz-tasarim.md` (onay bekliyor).
- 2026-10-30 kararı (kullanıcı): Geleneksel yöntem (makale) ile yeni yöntem **eklem boşluğunun mm ölçümünde** karşılaştırılacak. Teslim tarihi henüz belirtilmedi.
- 2026-10-30: Uygulama planı yazıldı: `docs/plans/2026-10-30-jsw-mm-prognoz.md` (9 görev, kullanıcı incelemesi bekliyor).
- 2026-10-30: Tasarım belgesi **onaylandı**. Parça 2'deki dört model (A, A+G, B, B+G) zorunlu; hepsi önceden belirlendiği şekilde eğitilip sonuçtan bağımsız olarak birlikte raporlanacak.
- 2026-10-30: Kullanıcıya soruldu: hoca makaleyle KL doğruluğu karşılaştırması da bekliyor mu? Tasarımda kapsam dışı; beklenirse ek analiz olarak eklenebilir (cevap bekleniyor).
- 2026-10-31: Bağımsız inceleme sonrası kullanıcıya soruldu: makalenin eksik Algoritma 3 kuralıyla geleneksel yöntem testte bir kez daha ölçülsün mü (ek analiz olarak etiketlenir, testin ikinci kullanımı)? (cevap bekleniyor)
- 2026-10-31 kararı (kullanıcı): İki yeni iş eklenecek, ikisi de ayrı bir tasarım belgesinde tanımlanacak (hazırlanıyor).
  - (1) **Takip deneyi:** 4. yıl (V06) röntgenleri NDA'dan alınacak. Mevcut CNN, yeniden eğitilmeden bu röntgenleri ölçecek. CNN'in gördüğü değişim (4. yıl − başlangıç) uzmanların gördüğü değişimle karşılaştırılacak. Aynısı makale tarifiyle yazdığımız geleneksel yöntemle de yapılıp iki yöntem değişim ölçümünde karşılaştırılacak.
  - (2) **Tahmin başarısını artırma:** 4 yıllık daralma tahmininde ezbere dayanmayan en yüksek başarı aranacak. Parça 2'nin test kümesi bir kez kullanıldığı için, yeni yöntemlerin dürüst değerlendirmesi tasarımda ayrıca ele alınacak.
  - Bu karar, ilk tasarımdaki (2026-10-30) "sonraki yılların röntgenleri indirilmeyecek" kararının yerini aldı. Tasarımın §3 ve §11'ine not düşüldü. Takip görüntüleri Parça 2 tahmin modellerine yine girdi olamaz.
  - Keşif (indirme yok): Elimizdeki NDA paketi (1251006, `image03.txt`) yalnızca V00 kayıtlarını içeriyor (93.091 satır, 4.794 bilateral PA diz röntgeni; ortalama ~9,8 MB, toplam ~46 GB). Bu yüzden 4. yıl röntgenleri için NDA'da yeni bir paket gerekiyor. Tahmini boyut, V00 ortalamasından hesaplandı (doğrulanmadı): Parça 2 kohortunun tamamı (~2.834 hasta) için ~28 GB, yalnızca val + test hastaları için ~8 GB. İndirme başlamadan önce kullanıcı onayı alınacak.
- 2026-11-01: Takip deneyinin tarifi kullanıcı tarafından onaylandı ("Tarif doğru"). Tüm Parça 2 kohortunun 4. yıl röntgenleri indiriliyor.
- 2026-11-01: Takip deneyinin tasarımı **ön kayıt** olarak yazıldı: `docs/design/2026-11-01-takip-deneyi-tasarim.md`. Belge, 4. yıl ölçüm sonuçları görülmeden yazıldı. Birincil sonuç: ana kümede (val + test, tam model) MAE_Δ(CNN) − MAE_Δ(geleneksel, Algoritma 3 kuralı açık); başarı ölçütü, %95 güven aralığının tamamen 0'ın altında olması. Değişim OAI ham ölçeğinde karşılaştırılır; her ziyaret kendi `impixsz / piksel aralığı` oranıyla çevrilir.
- 2026-11-01 kararı (kullanıcı: "tamam yapalım"): Parça 1'in test dizleri (905), geleneksel yöntemin **düzeltilmiş kuralıyla** (makalenin Algoritma 3, satır 7–10; `farther_tibia=True`) bir kez daha ölçülecek. Bu, testin ikinci kullanımı ve **sonradan yapılmış bir ek analiz** olarak etiketlenecek.
  - Yöntem önceden sabit: yapılandırma 100 mm / 224 piksel, referanslar Parça 1'deki gibi; değerlendirme ve tablolar `kneeoa.part1_eval.evaluate_part1` ile, önceden belirlenmiş analizle aynı.
  - Hiçbir ayar ya da seçim yapılmayacak. Önceden belirlenmiş Parça 1 sonucu (kuralsız, 1,21 mm, "SAĞLANDI") birincil olarak kalacak; ek analiz yanında raporlanacak.
  - Bu not, ölçüm yapılmadan önce yazıldı.
  - **Sonuç** (`scripts/23_part1_alg3_test.py`, `reports/part1_traditional_alg3_ek.md`):
    - Kontrol: kuralsız satır, raporlanan sayıları birebir yeniden üretti (1,207 mm; fark −1,029 [−1,107; −0,955]).
    - **Kurallı:** geleneksel yöntemin MAE'si **1,007 mm**, sapma −0,813 mm, CCC 0,451; kapsam aynı (748/905, %82,7). CNN aynı dizlerde 0,178 mm.
    - Fark **−0,829 mm** [−0,893; −0,765]. **Karar yine SAĞLANDI.**
    - Kural geleneksel yöntemi yaklaşık 0,2 mm iyileştiriyor, ama CNN ile arasındaki fark büyük kalıyor. Val'deki sonuçla tutarlı (1,18 → 1,00 mm).
  - Parça 1 raporunun ilgili sınırlılık maddesi bu sonuca göre güncellendi; betik 15 yeniden çalıştırıldı. Sadece o madde değişti; sayılar ve şekiller aynı kaldı. Önceki hâli `reports/archive/pre_alg3_ek_2026-11-01/` altında.
- 2026-11-01 (kullanıcı isteği): Proje yerel bir **git deposu** oldu (dal `main`, uzak depo yok). İlk kayıt `0ec9c88`: 105 dosya; kod, belgeler, raporlar ve 16 grafik. `.gitignore` sıkılaştırıldı: V06 ve iç içe kontrol sayfaları, `spikes` görüntüleri, her yerdeki `*.csv`, dizi ve ağırlık dosyaları, makale PDF'i depo dışında. Kayıtta veri, röntgen ya da hasta tablosu olmadığı doğrulandı. GitHub'a gönderilmeden önce, örnek OAI kimliği geçen 4 satır gözden geçirilmeli: `tests/test_jsw_model.py`, `scripts/07_final_report.py`, `scripts/11_build_crop_viewer.py`, `reports/FINAL_REPORT_TR.md`.
- 2026-11-01 kararı (kullanıcı: "bunu yapalım, hemen başlayalım"): **Güvensizlik skoru** deneyi. 6 modelin (tam model ve kat 0–4) aynı dizdeki tahminlerinin standart sapması, tam modelin hatalı ölçümlerini ayırt edebiliyor mu? Ön kayıt `docs/design/2026-11-01-guvenilirlik-skoru-tasarim.md`; 6 modelin val/test ölçümleri görülmeden yazıldı. Yalnızca val ve test dizleri kullanılacak. Eşik τ, val'deki u değerlerinin %95'lik dilimi. Birincil sonuç: test V00'da MAE(işaretli) − MAE(işaretsiz), hasta düzeyinde bootstrap; başarı, %95 güven aralığının tamamen 0'ın üstünde olması.
- 2026-11-01 kararı (kullanıcı: "ilk özgün araştırmamız bittiyse bulgularını kaydet ve buna geçelim"): Güvensizlik skoru deneyi tamamlandı ve git'e kaydedildi. Sıradaki deney: **12. ay röntgenleriyle erken ilerleme tespiti** (CNN'in 12. aydaki küçük değişim ölçümü, 4 yıl sonra ilerleyecek dizleri önceden gösterebilir mi?). Önerideki tahmini indirme (OAI12MonthImages, kohort için ~20–28 GB) bu kararla onaylandı sayılıyor; kesin boyut paket hazırlanınca ölçülecek, 28 GB'ı aşarsa yeniden onay alınacak. Tasarım ve ön kayıt sonuçlar görülmeden yazılacak.
- 2026-11-01: Erken ilerleme deneyinin tasarımı **ön kayıt** olarak yazıldı: `docs/design/2026-11-01-erken-ilerleme-tasarim.md`. 12. ay görüntüleri ve bu görüntülerdeki ölçümler görülmeden yazıldı. Birincil sonuç: testte AUC(B + ΔC) − AUC(B); olay, 12–48 ay arasında uzman ölçümüyle 0,7 mm'den fazla daralma. Kullanıcı onayı bekleniyor.
- 2026-11-01 kararı (kullanıcı: "onaylıyorum ... yap ne yapılacaksa"): Erken ilerleme ön kaydı **onaylandı**. Uygulama planı yazıldı ve satır içi yürütülüyor; plan incelemesini kullanıcı bana bıraktı.
- 2026-11-01 kararı (kullanıcı): 12. ay deneyi ve ardından 'daralmanın yeri' deneyi, kullanıcıya soru sorulmadan bitirilecek. Daralmanın yeri ön kaydı yazıldı ve deney tamamlandı (yukarıda).
- 2026-11-02: Erken ilerleme ve daralmanın yeri deneyleri tamamlandı. Git kaydı kullanıcının dönüşünü bekliyor.
- 2026-11-02 kararı (kullanıcı): Ek analizler A (değişim güvensizliği), B (ağrı), C (KL/JSN), D (ısı haritaları) yapıldı; etiket verimliliği yapılmadı. Kullanıcı başka kurumların röntgenleriyle doğrulamayı sordu: gerçek dış veri ayrı başvuru ve 'yalnızca NDA OAI' kuralının değişmesini gerektirir; şimdilik OAI'nin 5 klinik merkezi arasında merkez dışı doğrulama önerildi (kullanıcı kararı bekleniyor).
- 2026-11-02 kararı (kullanıcı): Merkez dışı doğrulama yapıldı (yukarıda). Ön kayıttaki ölçüt sağlanmadı; ikincil analiz kaybın büyük ölçüde merkeze özgü olmadığını gösterdi. Son günlerin işleri git'e kaydedilmeyi bekliyor.
- 2026-11-03: Hocaya verilecek makalenin İngilizce taslağı hazırlandı: `reports/paper/paper_en.md` (kaynak), `paper_en.docx` ve `paper_en.pdf` (12 sayfa). Röntgenli şekiller `reports/paper/figures_xray/` altında ve git dışında (`scripts/36_paper_figures.py`). **GitHub'a gönderilmeden önce:** `reports/figures/isi_haritalari.png` OAI röntgen kırpıntıları içeriyor ve `33748db` kaydında; geçmişten çıkarılmalı. Ayrıca örnek OAI kimliği geçen 4 dosya gözden geçirilmeli.
- 2026-11-04: Makaleye danışman (Doç. Dr. Pınar Karadayı ATAŞ) ve NDA'nın OAI'ye özel teşekkür metni (manuscript-preparation sayfası; koleksiyon 2343) eklendi. NDA DUC (Temmuz 2026) paylaşım maddeleri incelendi: ham veri yalnızca aynı izin grubunda geçerli DUC'si olan kişilerle paylaşılabilir (madde 1); yeniden tanımlamaya yardım edebilecek türetilmiş veri yayımlanmaz, NDA Study dışında denek düzeyinde türetilmiş veri dağıtmadan önce Help Desk onayı (madde 3); her yayın ya da kamuya açık sonuç için NDA Study ve DOI (madde 11); her sunum ve yayında teşekkür (madde 12); erişim 1 yıl, kapanışta veriler ve türevler silinir (madde 9, 17). Kullanıcıya, görsel kontrollerde röntgenlerin ve kimlik içeren tabloların Anthropic sunucularına gönderildiği açıkça bildirildi; kurumuna ya da NDA Help Desk'e sorması önerildi.
- 2026-12-01 (kullanıcı isteği): Proje klasörü düzenlendi. Geçersiz olanlar Çöp Kutusu'na taşındı (`~/.Trash/proje_temizlik_2026-12-01`): `scripts/exploration/`, `spikes/`, `reports/archive/`, `data/processed/archive/`, eski günlükler, kullanılmayan 5 manifest listesi, gizli çalışma klasörleri. Teslim belgeleri `teslim/` altında toplandı (makale `teslim/makale/`, Yapılanlar ve Bulgular, Kod Rehberi, referans makale). Planlar `docs/plans/`, eşleşmeyen kayıtlar `data/processed/unmatched_records.csv`; betik 04, 06, 07 ve 36'nın yolları güncellendi. Arel şablonlu tez raporu kullanıcı isteğiyle Çöp Kutusu'na taşındı.
