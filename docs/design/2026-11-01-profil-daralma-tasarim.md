# Tasarım: Daralmanın yeri — eklem boyunca 4 yıllık değişim profili

Durum: **ön kayıt — profil değişimleri hesaplanmadan ve görülmeden yazıldı** · Tarih: 2026-11-01

- Kullanıcı bu deneyi istedi ("3. daralmanın eklemin neresinde olduğu kısma geç, onu da bitir") ve ayrıntıları bana bıraktı ("bana bir şey sorma").
- Bu belgedeki ayrıntılar benim kararlarım. Sonuçlar görüldükten sonra bir karar değişirse, değişiklik tarihiyle ve gerekçesiyle `docs/research_log.md`'ye yazılır; ilk hâli silinmez.

İlgili belgeler: `docs/design/2026-11-01-takip-deneyi-tasarim.md`, `reports/takip_change.md`, `docs/research_log.md`

---

## 1. Amaç

- Takip deneyi, CNN'in eklemdeki **en dar noktanın** 4 yıllık değişimini uzman kadar iyi ölçtüğünü gösterdi.
- CNN aslında tek bir sayı değil, eklem boyunca **17 noktalık bir profil** ölçüyor: medialde 7, lateralde 9 nokta, artı en dar nokta. Bunlar OAI'nin sabit konumları (`jsw150…jsw300`, `ljsw700…ljsw900`; tibia genişliğine göre oran).
- Makalenin geleneksel yöntemi her bölmede yalnızca en dar noktayı veriyor; profil ölçmüyor.

**Soru:** CNN, daralmanın eklem boyunca **nerede** olduğunu ölçebiliyor mu? Yani konum konum ölçtüğü değişimler, her konuma aynı değişimi veren tek bir ortalamadan daha mı doğru?

## 2. Hedef olmayanlar

- CNN'i yeniden eğitmek ya da herhangi bir ayar yapmak.
- Yeni görüntü indirmek: veri elimizde (`data/processed/takip_measurements.csv`, OAI uzman okumaları).
- Geleneksel yöntemle profil karşılaştırması: geleneksel yöntem profil üretmiyor. Bu, raporda bir sınır olarak değil, CNN'in fazladan yeteneği olarak yazılır.

## 3. Bu belge yazılmadan önce görülenler (dürüstlük notu)

- Yalnızca kapsam sayıları:
  - val + test'te iki ziyarette kullanılabilir kırpıntısı olan 1.428 diz var.
  - Bunların 1.403'ünde uzmanın iki ziyarette de tam medial profili, 1.179'unda tam lateral profili var.
  - Train'de tam medial profili olan 3.407 diz var.
  - val + test'te tam medial profili olan medial ilerleyen (uzman Δ ≤ −0,7 mm) diz sayısı 331.
- Hiçbir profil değişimi hesaplanmadı ya da görülmedi.

## 4. Veri ve tanımlar

- **Dizler:** Takip deneyinin dizleri; ölçümler `takip_measurements.csv`'de.
  - CNN her dizi iki ziyarette aynı modelle ölçtü: train'de kendi kat modeli, val/test'te tam model.
- **Uzman profili:** `oai_kxrquantjsw01`, proje 16, V00 ve V06. OAI ham ölçeği.
- **Ölçek:** CNN profili her ziyaretin kendi oranıyla ham ölçeğe çevrilir: `ham = kırpıntı ölçeği × impixsz / piksel aralığı` (`kneeoa.takip.to_raw`).
- **Konum başına değişim:**
  - Δ_uzman(k) = E48(k) − E0(k);
  - Δ_CNN(k) = CNN48(k) − CNN0(k).
- **Tek ortalama (konumdan bağımsız) tahmin:** Δ̄_CNN = bir bölmedeki Δ_CNN(k) değerlerinin ortalaması. Bu değer bölmenin her konumuna aynen verilir.
  - Bu kıyas yalnızca **şekli** sınar: iki tahmin de CNN'in kendi ölçümlerinden geliyor ve aynı toplam daralmayı taşıyor.
- **Profil hatası:** bir bölmede |Δ_CNN(k) − Δ_uzman(k)|'nin konumlar üzerinden ortalaması.
- **Tek ortalama hatası:** |Δ̄_CNN − Δ_uzman(k)|'nin konumlar üzerinden ortalaması.
- **Tam profil:** Bölmenin bütün konumları iki ziyarette de hem uzmanda hem CNN'de dolu. Eksik profilli diz o bölmenin analizinden çıkar.
- **İlerleme:**
  - medial: takip deneyindeki `event`, uzmanın en dar nokta Δ'sı ≤ −0,7 mm;
  - lateral: uzmanın 9 lateral konumdaki en küçük değerinin değişimi ≤ −0,7 mm.

## 5. Birincil sonuç ve başarı ölçütü (ön kayıt)

- **Küme:** val + test, medial ilerleyen dizler, tam medial profil.
- **Birincil sonuç:** ortalama profil hatası − ortalama tek ortalama hatası (medial, 7 konum).
- **Güven aralığı:** Hasta düzeyinde eşleştirilmiş bootstrap, 2.000 tekrar, tohum 2026 (`kneeoa.metrics.paired_bootstrap`, diz × konum satırları, gruplar hasta).
- **Karar cümleleri:**
  - %95 güven aralığı tamamen 0'ın altındaysa → **"CNN, daralmanın medial eklem boyunca nerede olduğunu ölçebiliyor: konuma özgü değişimleri, tek bir ortalama değişimden daha doğru."**
  - Aralık 0'ı içeriyorsa → **"Bu veride CNN'in daralmanın yerini ölçtüğü gösterilemedi."**
  - Aralık tamamen 0'ın üstündeyse → **"Bu veride CNN'in daralmanın yerini ölçtüğü gösterilemedi; konuma özgü değişimleri tek bir ortalamadan anlamlı ölçüde kötü."**
- **Neden ilerleyen dizler?** "Daralma nerede" sorusu, daralan dizlerde anlamlı. Daralmayan dizlerde değişim çoğunlukla ölçüm gürültüsü.
  - Seçim uzmanın en dar nokta değişimine göre yapılıyor; CNN ölçümleri seçime girmiyor.

## 6. İkincil sonuçlar (tanımlayıcı, anlamlılık iddiası yok)

1. **Aynı test başka kümelerde:**
   - val + test'in bütün dizlerinde ve ilerlemeyen dizlerinde (medial);
   - lateral bölmede, lateral ilerleyen dizlerde ve bütün dizlerde.
2. **Konum başına uyum** (val + test, tam profilli bütün dizler; 16 konum):
   - diz sayısı;
   - MAE_Δ, ortalama sapma, CCC_Δ;
   - CNN ve uzman için SRM.
3. **En çok daralan konum** (medial ilerleyen dizler):
   - uzmanın ve CNN'in en çok daralan konumunun (en küçük Δ) aynı olma oranı;
   - en fazla bir konum farkla aynı olma oranı.
   - **Şans düzeyi:** İki konum birbirinden bağımsız olsaydı beklenen oran: Σ_k p_uzman(k) · p_CNN(k), ±1 için komşu konumlar da dahil.
4. **Ortalama değişim profili** şekli: medial ilerleyen, medial ilerlemeyen ve lateral ilerleyen dizlerde, konum başına ortalama Δ_uzman ve Δ_CNN.
5. **Destekleyici küme:** Birincil sonuç train dizlerinde (kat modelleri).

## 7. Başarısızlık sayılacaklar

- Konumların, kümelerin ya da eşiğin sonuçlara bakılarak seçilmesi.
- CNN'in yeniden eğitilmesi.
- Sentetik veri ya da çalıştırılmadan yazılmış sayılar.

## 8. Önceden bilinen sınırlılıklar

- CNN'in konum tahminleri birbirine bağlı (aynı ağın çıktıları). Profil şekli kısmen CNN'in öğrendiği "tipik şekilden" gelebilir. Bu yüzden ikincil 3'te şans düzeyi verilir.
- Tek ortalama kıyası yalnızca şekli sınıyor. Toplam daralma miktarının doğruluğu takip deneyinde zaten ölçüldü.
- Uzmanın konum ölçümlerinin de okuma hatası var. Konum başına değişim, en dar nokta değişiminden daha gürültülü olabilir.
- val + test dizleri daha önce takip deneyinde ve güvensizlik skorunda kullanıldı. Burada yeni bir soru soruluyor ve hiçbir seçim veriye bakılarak yapılmıyor.
- Konumlar OAI yazılımının tibia genişliğine göre tanımladığı noktalar; CNN bunları dolaylı olarak öğrendi.
- Sonuçlar OAI içi.

## 9. Çıktılar

- **Kod:** `kneeoa/profil.py` ve `tests/test_profil.py` (testler önce yazılır).
- **Betik:** `scripts/28_profil_evaluate.py`.
- **Rapor:** `reports/profil_daralma.md` ve `reports/figures/profil_degisim.png`.
- `docs/research_log.md` güncellenir.

## 10. Kimin kararı

- **Kullanıcının:** deneyin kendisi; CNN profil değişiminin uzman profil değişimiyle karşılaştırılması.
- **Benim:** geri kalan her şey:
  - tek ortalama kıyası;
  - ilerleyen dizlerle sınırlı birincil küme;
  - lateral ilerleme tanımı;
  - ikincil analizler.
