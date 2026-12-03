# Tasarım: Röntgenden milimetrik eklem boşluğu ölçümü ve 4 yıllık daralma tahmini

Durum: **kullanıcı tarafından onaylandı (2026-10-30)** · Tarih: 2026-10-30
Ek (2026-10-31): Kullanıcı, 4. yıl röntgenleriyle bir **takip deneyi** ve **tahmin başarısını artırma** çalışması eklenmesine karar verdi. Bu iki iş ayrı bir tasarım belgesinde ele alınacak (hazırlanıyor). Aşağıdaki §3 ve §11'deki "sonraki yılların röntgenleri indirilmeyecek" kararı bu tarihte değişti. Bu belgenin Parça 1 ve 2 için söyledikleri geçerliliğini koruyor.
İlgili kayıtlar: `docs/research_log.md`, `README.md`

---

## 1. Amaç ve neden

Referans makale (Helaly ve ark., MBEC 2025) diz röntgeninden eklem boşluğu daralmasını (JSN) ve osteofitleri eğitimsiz, kural tabanlı bir yöntemle ölçüp KL derecesi çıkarıyor. Makalenin kendi yazdığı sınırlılıklar:
- ölçümler **piksel** cinsinden, kalibrasyonsuz;
- **klinik bilgi** kullanılmıyor;
- yalnızca **tek bir zaman noktasına** bakılıyor;
- 450 görüntüyle ve kendi etiketleriyle değerlendirilmiş.

Bu projenin novelty'si **aynı konuda yeni bulgular** üretmek; aynı tür modelle daha yüksek doğruluk yarışı değil (kullanıcı kararı). İki parça birbirine bağlı bir hikâye kuruyor:

- **Parça 1 — Ölçüm:** Bilgisayar röntgenden eklem boşluğu genişliğini (JSW) **milimetre** olarak ölçsün. Bu ölçüm, OAI uzmanlarının mm ölçümleriyle (cevap anahtarı) doğrulanır ve makalenin geleneksel yöntemiyle aynı test dizlerinde karşılaştırılır.
- **Parça 2 — Geleceği tahmin:** Röntgen görüntüsü, uzman ölçümleri ve klinik bilgilerin **ötesinde**, eklem boşluğunun 4 yılda ne kadar daralacağına dair ek bilgi taşıyor mu? Hangi faktörler belirleyici?

Gerekçe: Yeni bir hastada OAI uzman ölçümleri yoktur, sadece röntgen vardır. Tablolar burada eğitim ve kontrol için cevap anahtarı olarak kullanılır; projenin konusu röntgen görüntü analizi olarak kalır.

## 2. Hedefler

1. Röntgen kırpıntısından medial minimum JSW'yi (mJSW) ve sabit konumlu JSW profilini (medial 7 nokta, lateral 9 nokta) mm olarak tahmin eden bir yöntem.
2. Bu yöntemin OAI uzman ölçümlerine göre hatasının raporlanması: MAE, uyum ve Bland–Altman. Rapor kompartman, KL grubu ve cihaz bazında ayrılmalı.
3. Makalenin geleneksel JSW ölçüm hattının yeniden uygulanması ve **aynı test dizlerinde** yukarıdaki yöntemle karşılaştırılması. Hocanın istediği "geleneksel yöntem ve novelty karşılaştırması" budur.
4. 4 yıllık (48. ay, V06) medial mJSW kaybının tahmini. Hedef iki şekilde ele alınır: sürekli değer (mm) ve "≥ 0,7 mm daraldı mı" (ikili).
5. Dört bilgi düzeyinin aynı test kümesinde karşılaştırılması:

   | Model | Klinik | Uzman baseline ölçümleri (tablo) | Röntgenden türetilen bilgi |
   |---|---|---|---|
   | A | ✓ | | |
   | A+G | ✓ | | ✓ |
   | B | ✓ | ✓ | |
   | B+G | ✓ | ✓ | ✓ |

   Ana soru: **B+G, B'den anlamlı ölçüde iyi mi?** Yan soru: A+G, B'ye ne kadar yaklaşıyor? Yani röntgen uzman ölçümlerinin yerini tutabiliyor mu? Her iki sonuç da raporlanabilir bulgudur.

   **Kullanıcı kararı (2026-10-30):** Dört modelin hepsi zorunlu.
   - Hepsi aynı veri, aynı bölmeler ve aynı yöntemle eğitilir.
   - Sonuçtan bağımsız olarak dördü birlikte raporlanır.
   - "Önce birini dene, tutmazsa diğerine geç" yaklaşımı kullanılmaz.
6. Hangi faktörlerin tahminde belirleyici olduğunun gösterilmesi. Ayrıca erken evre (KL 0–1) ve KL ≥ 2 alt grupları ayrı ayrı raporlanmalı; bu, makalenin "erken evre" temasına bağlanır.

## 3. Hedef olmayanlar

- KL sınıflandırma doğruluğunda makaleyle yarışmak.
- ~~Sonraki yılların röntgenlerini indirmek. Takip ölçümleri tablolarda hazır.~~ **2026-10-31'de değişti:** takip deneyi için 4. yıl röntgenleri eklenecek (ayrı tasarım). Parça 2'nin tahmin modellerinde takip görüntüleri yine **girdi olamaz** (§4).
- Osteofit mm ölçümünü geliştirmeye devam etmek. Fizibilite denemesi ölçütü sağlamadı; ek/ön bulgu olarak kalacak.
- MR verisi, klinik kullanım için bir uygulama veya arayüz.

## 4. Başarısızlık sayılacaklar (bunlar olursa sonuç geçersiz)

- Test kümesine bakılarak model, eşik ya da özellik seçimi yapılması. Test kümesi en sonda **bir kez** kullanılır.
- Bir hastanın dizlerinin farklı bölümlere düşmesi. Bölme `data/processed/splits_v00.csv` ile sabit.
- Parça 2'de girdi olarak **takip ziyaretlerinden** herhangi bir bilgi kullanılması. Girdiler yalnızca baseline (V00).
- Eksik değerlerin tüm veriyle doldurulması. Doldurma ve ölçekleme yalnızca eğitim kümesinden öğrenilir.
- Sentetik veri ya da çalıştırılmadan yazılmış sayılar.
- "Önem" analizlerinin nedensellik gibi sunulması.

## 5. Kısıtlar

- **Veri:** Yalnızca NDA'dan indirilmiş OAI verisi, yerelde kalır (NDA kullanım koşulları). Dış servislere ham veri gönderilmez.
- **Donanım:** Apple Silicon Mac. Derin öğrenme için PyTorch ve MPS (Mac GPU) kullanılacak. Bu yeni bir bağımlılık.
- **Makalenin yöntemi** için DexiNed'in resmî ağırlıkları gerekiyor (BIPED ile eğitilmiş). Bunlar resmî depodan indirilecek; lisansı kontrol edilmeli.
- Kırpıntılar: `data/processed/knee_crops_v00/`, 0,14 mm/piksel, 140 × 140 mm, aynalanmamış. `medial_side_in_crop` sütunu iç tarafın yönünü verir. Yalnızca `crop_usable = True` kırpıntılar kullanılır.

## 6. Veri ve kohortlar (gerçek sayılar)

| Kullanım | Diz | Eğitim / doğrulama / test |
|---|---|---|
| Parça 1: baseline medial mJSW (proje 16) | 6.164 | 4.338 / 920 / 906 |
| Parça 1: medial profil 7 noktanın tamamı | 6.106 | |
| Parça 1: lateral profil 9 noktanın tamamı | 5.362 | |
| Parça 2: baseline ve 48. ay mJSW, baseline mJSW > 0 | 4.894 (2.834 hasta) | 3.459 / 716 / 719 |
| Parça 2: 4 yılda ≥ 0,7 mm kayıp | 1.212 (%24,8) | 870 / 180 / 162 |

Parça 2 kohortundaki KL dağılımı: KL0 1.190, KL1 820, KL2 1.874, KL3 888, KL4 122.

## 7. Parça 1 — Milimetrik JSW ölçümü

### 7.1 Etiketler (cevap anahtarı)
OAI `oai_kxrquantjsw01`, proje 16, V00:
- `mcmjsw` (medial minimum JSW);
- `jsw150…jsw300` (medial profil);
- `ljsw700…ljsw900` (lateral profil).

Kalite bayrakları (`nommjsw`, `nomjswx`, `noljswx`, `incplm`, `incpll`, `mjswbb`) etiket maskesi olarak kullanılır. Bayraklı değerler kayba girmez ama ayrıca raporlanır.

**Lateral minimum JSW için doğrudan bir etiket yok.** Lateral profildeki en küçük değer yaklaşık karşılık olarak kullanılır ve raporda böyle adlandırılır.

### 7.2 Geleneksel yöntem (makalenin hattı)
Makalenin JSW ile ilgili kısmı, makaledeki parametrelerle yeniden uygulanır:
1. CLAHE (clip 2,0, 8 × 8).
2. DexiNed, eğitimsiz kullanım.
3. Eşikleme (100).
4. Template matching ile eklem bölgesi.
5. 8 bölgeye ayırma.
6. Kurallarla femur/tibia kenar takibi (Algoritma 1–4).
7. Sütun bazında JSW hesabı.

Piksel → mm çevrimi kırpıntı ölçeğiyle (0,14 mm/piksel) yapılır. Medial ve lateral kompartmanın minimumu alınır. Makaleden sapılan her nokta (ör. ROI için şablon seçimi) raporda belirtilir.

Makalede belirtilmeyen iki nokta için kararlarım:
- Algoritmaların kullandığı "sağlıklı referans boşluk" (benchmark gap), eğitim kümesindeki KL 0 dizlerinden hesaplanır.
- Makale çalışma çözünürlüğünü belirtmiyor. Yönteme adil davranmak için iki çözünürlük denenir: tam kırpıntı ve makaledeki veri setine benzer küçültülmüş boyut. Doğrulama kümesinde daha iyi sonuç veren, testte kullanılır.

### 7.3 Bizim yöntemimiz
Kırpıntıdan JSW değerlerini **doğrudan mm olarak** tahmin eden denetimli bir derin öğrenme regresyon modeli:
- **Girdi:** Kırpıntı. Sol dizler aynalanır, böylece iç taraf hep aynı yanda olur.
- **Çıktı:** mJSW + medial profil + lateral profil (toplam 17 değer).
- **Kayıp:** Eksik veya bayraklı etiketler maskelenir.
- **Omurga:** ImageNet ile ön-eğitilmiş bir CNN.
- **Eğitim düzeni:** Eğitim kümesinde eğitilir, doğrulama kümesiyle durdurulur ve ayarlanır, testte bir kez değerlendirilir.

### 7.4 Değerlendirme
Test kümesinde her iki yöntem için:
- MAE ve RMSE (mm);
- Pearson r ve Lin uyum katsayısı (CCC);
- Bland–Altman (ortalama fark, %95 uyum sınırları).

Sonuçlar kompartman, KL grubu ve cihaz/modalite bazında ayrı ayrı verilir. İki yöntemin farkı için **hasta düzeyinde yeniden örneklemeli (bootstrap) %95 güven aralığı** hesaplanır.

### 7.5 Başarı ölçütü (önceden konuluyor, benim kararım)
Parça 1 şu iki koşul sağlanırsa başarılı sayılır:
1. Medial mJSW için bizim yöntemin MAE'si geleneksel yöntemden düşük olmalı ve farkın %95 güven aralığı 0'ı içermemeli.
2. Bizim yöntem ile uzman mJSW arasındaki CCC ≥ 0,80 olmalı.

## 8. Parça 2 — 4 yıllık daralma tahmini

### 8.1 Hedefler
Hedef yalnızca **medial** kompartman (benim kararım). OAI'deki standart mJSW ölçümü medial taraf için yapılmış; daralma da en sık orada görülüyor.
- Sürekli: Δ = mJSW(48. ay) − mJSW(baseline), mm.
- İkili: Δ ≤ −0,7 mm. Bu eşik OAI ilerleme çalışmalarında kullanılan bir eşik; kaynağı doğrulanıp yöntem bölümünde atıf verilecek.

### 8.2 Girdi grupları (yalnızca baseline)
- **Klinik:** `feature_dictionary.csv` içindeki 23 `clinical_feature` değişkeni + yaş + cinsiyet.
- **Uzman ölçümleri:**
  - mJSW, medial/lateral JSW profili;
  - KL;
  - OARSI JSN ve osteofit dereceleri;
  - FTA;
  - JSW ölçüm koşulları (`bmang` vb.).

  Buradaki baseline JSW/JSN değerleri hedefle aynı şeyin geçmişteki hâli olduğu için girdi olarak meşru. Hedef ise gelecekteki değişim.
- **Görüntü (G):**
  - Parça 1 modelinin baseline tahminleri (yaklaşık lateral minimum dahil);
  - görüntü temsili: Parça 1 ağının iç katman çıktısından, eğitim kümesinde öğrenilen bir boyut indirgemeyle elde edilen az sayıda bileşen.

  **Sızıntı önlemi (benim kararım):** Parça 1 modeli eğitim dizlerinin etiketlerini gördüğü için, eğitim dizlerindeki G değerleri **çapraz üretimle** hesaplanır. Eğitim kümesi hasta düzeyinde 5 parçaya bölünür; her parçanın G değerleri, o parçayı görmemiş modelden alınır. Doğrulama ve test dizlerinin G değerleri, tüm eğitim kümesiyle eğitilmiş modelden gelir.

### 8.3 Modeller
Her bilgi düzeyi için aynı iki tür model kullanılır:
- düzenlileştirilmiş lojistik / doğrusal regresyon (eksikler: eğitimden öğrenilen medyan + eksiklik göstergesi);
- gradyan artırma (eksik değerleri kendisi işler).

Hiperparametreler, eğitim kümesinde hasta düzeyinde gruplanmış çapraz doğrulamayla seçilir. Doğrulama kümesi model seçimi için kullanılır.

### 8.4 Değerlendirme
- **İkili hedef:** AUC, PR-AUC, Brier skoru ve kalibrasyon.
- **Sürekli hedef:** MAE ve R².
- **Model karşılaştırmaları:** A, A+G, B ve B+G, test kümesinde hasta düzeyinde bootstrap ile eşleştirilmiş farklar ve %95 güven aralıklarıyla karşılaştırılır.
- **Alt gruplar:** KL 0–1 ve KL ≥ 2.
- **Belirleyici faktörler:** Test kümesinde permütasyon önemi; ilişki olarak sunulur, nedensellik olarak değil.

### 8.5 Bulgu olarak yorum
- B+G'nin B'ye göre AUC farkının güven aralığı 0'ın üstündeyse: **"Röntgen, uzman ölçümleri ve klinik bilgilerin ötesinde prognostik bilgi taşıyor."**
- Aralık 0'ı içeriyorsa: **"Bu veride ek bilgi saptanmadı."**

Her iki durum da raporlanır.

## 9. Osteofit ön bulgusu
Fizibilite denemesinin sonuçları (`docs/research_log.md`) raporun ek bulgular kısmında yer alacak. Bu tasarım kapsamında ek bir çalışma yapılmaz.

## 10. Çıktılar
- Betikler `scripts/` altında sırayla (12'den itibaren):
  - Parça 1 için veri hazırlığı, geleneksel yöntem, model eğitimi ve değerlendirme;
  - Parça 2 için kohort oluşturma, özellik setleri, modeller ve değerlendirme.
- Sonuç raporları: `reports/part1_jsw_measurement.md` ve `reports/part2_prognosis.md`. Bunlara tablolar ve şekiller (Bland–Altman, kalibrasyon, önem grafikleri) eşlik eder; tüm sayılar betiklerden üretilir.
- Her adımın sonunda `docs/research_log.md` güncellenir.
- Eğitilmiş model ağırlıkları `data/` altında tutulur (paylaşılmaz).

## 11. Kimin kararı

**Kullanıcının verdiği kararlar:**
- Novelty yeni bulgu odaklı olacak, doğruluk yarışı değil.
- Birden fazla novelty olabilir, ama bağlantılı olmalılar.
- ~~Sonraki yılların röntgenleri şimdilik indirilmeyecek.~~ **2026-10-31:** 4. yıl röntgenleri takip deneyi için eklenecek (ayrı tasarım; indirme boyutu ve paket ayrıca onaylanacak).
- Osteofit mm ölçümü ön bulgu olarak kalacak.
- İki parçalı JSW planı ilerletilecek.
- Geleneksel ve yeni yöntem eklem boşluğunun mm ölçümünde karşılaştırılacak.

**Benim kararlarım (değiştirilebilir):**
- 48. ay ve 0,7 mm eşiği.
- Parça 1 başarı ölçütleri (MAE farkı, CCC ≥ 0,80).
- Model türleri (CNN regresyon; lojistik/doğrusal + gradyan artırma).
- A / A+G / B / B+G düzeni.
- Metrikler ve bootstrap yöntemi.
- Lateral minimum için profil minimumu yaklaşımı.
- Parça 2 hedefinin yalnızca medial kompartman olması.
- Eğitim dizlerinin G değerlerinin 5 katlı çapraz üretimle hesaplanması.
- Makale yöntemi için referans boşluğun KL 0 eğitim dizlerinden alınması ve çözünürlüğün doğrulama kümesinde seçilmesi.

**Uygulayıcıya bırakılanlar:**
- CNN mimarisi, girdi çözünürlüğü, veri artırma ve hiperparametreler.
- Gradyan artırma kütüphanesi.
- Görüntü temsilinin boyutu.
- Kod yapısı ve şekil stilleri.

## 12. Doğrulanması gereken teknik noktalar (uygulamaya başlarken)

1. OAI JSW değerleri büyütme düzeltmesi yapılmamış `impixsz` ile hesaplanmış. Bu değerin DICOM `PixelSpacing` ile aynı olup olmadığı kontrol edilmeli; farklıysa ölçekler hizalanmalı.
2. JSW profilindeki "x" konumlarının (0,150 … 0,900) tanımı ve kondil genişliği (`cfwdth`) ile ilişkisi OAI belgesinden doğrulanmalı.
3. 0,7 mm eşiğinin kaynağı doğrulanmalı.
4. DexiNed ağırlıklarının lisansı ve sürümü doğrulanmalı.

## 13. Sorular ve cevaplar

1. **Geleneksel ve yeni yöntem neyde karşılaştırılacak?**
   - **Kullanıcı kararı (2026-10-30):** Eklem boşluğunun milimetre ölçümünde (Bölüm 7). KL sınıflandırmasında yarış yapılmayacak.
   - Makalenin yöntemi test dizlerinde çalıştırıldığında verdiği KL doğruluğu ek bilgi olarak raporlanabilir. Bunun için ayrı bir KL modeli kurulmaz.
2. **Teslim tarihi:**
   - Henüz belirtilmedi.
   - **Varsayım (benim kararım):** Sabit bir tarih yok. Parça 1 tamamen bitmeden Parça 2'ye geçilmez.
   - Süre daralırsa Parça 2'de görüntü bilgisi (G) yalnızca Parça 1'in mm tahminleriyle sınırlanır; iç katman temsili atlanır.
