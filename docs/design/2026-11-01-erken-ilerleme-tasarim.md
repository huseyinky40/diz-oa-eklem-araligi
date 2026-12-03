# Tasarım: Erken ilerleme deneyi — 12. ay röntgenleriyle sonraki 3 yılın tahmini

Durum: **ön kayıt — 12. ay görüntüleri ve bu görüntülerdeki CNN ve geleneksel yöntem ölçümleri görülmeden yazıldı** · Tarih: 2026-11-01

- Kullanıcı deneyi seçti ("buna geçelim") ve 12. ay röntgenlerinin indirilmesini onayladı (~20–28 GB).
- Kullanıcı deneyin makaledeki yerini onayladı ("yanlış ya da eksik olan yok"):
  - hocaya verilecek çok deneyli makalenin bir bölümü;
  - geleneksel yöntemle kafa kafaya karşılaştırma;
  - sonuç olarak **sonraki 3 yıldaki** ilerleme.
- Bu belgedeki diğer ayrıntılar benim kararlarım. Sonuçlar görüldükten sonra bir karar değişirse, değişiklik tarihiyle ve gerekçesiyle `docs/research_log.md`'ye yazılır; ilk hâli silinmez.

İlgili belgeler: `docs/design/2026-10-30-jsw-mm-ve-prognoz-tasarim.md` (Parça 2), `docs/design/2026-11-01-takip-deneyi-tasarim.md`, `docs/research_log.md`

---

## 1. Amaç

**Soru:** CNN'in başlangıç ile 12. ay arasında ölçtüğü eklem boşluğu değişimi, sonraki 3 yılda (12. aydan 48. aya) hızlı ilerleyecek dizleri, başlangıçta bilinenlerin ötesinde önceden gösterebilir mi?

**Neden önemli:** Klinik araştırmalarda hızlı ilerleyen hastaları erken seçmek değerli. Tek bir yıl sonra çekilen röntgenin otomatik ölçümü bu seçimi iyileştiriyorsa, uzman okuması beklemeden kullanılabilir.

**Makaledeki yeri:** CNN ile makalenin geleneksel yönteminin karşılaştırıldığı bölümlerden biri:
- ölçüm (Parça 1);
- tahmin (Parça 2);
- takip;
- "emin değilim" skoru;
- erken ilerleme (bu deney).

## 2. Hedef olmayanlar

- **CNN'i yeniden eğitmek** ya da 12. ay görüntüleriyle herhangi bir ayar yapmak.
- **Yeni model türü ya da yeni ayar ızgarası denemek.** Tahmin modelleri Parça 2'nin yordamıyla, aynı ızgarayla kurulur.
- **4. yılın kendi görüntüsünü tahmine katmak.** 48. ay yalnızca sonuçta (uzman okuması) kullanılır.
- **KL derecesi tahmini.**

## 3. Başarısızlık sayılacaklar

- Herhangi bir eşiğin, özelliğin ya da modelin **test sonucuna bakılarak** seçilmesi.
- Test dizlerinin eğitime ya da seçime girmesi.
- CNN'in yeniden eğitilmesi.
- Sentetik veri ya da çalıştırılmadan yazılmış sayılar.

## 4. Bu belge yazılmadan önce görülenler (dürüstlük notu)

- Kapsam sayıları:
  - Kohorttaki 2.826 hastanın 2.699'unun 12. ay röntgeni var.
  - 4.881 kohort dizinin 4.636'sında uzmanın 12. ay okuması (proje 16) var.
  - 12. ay cihazları başlangıçtakilerle aynı.
- Uzman okumalarından, yapılabilirliği görmek için bütün kohortta hesaplanan tanımlayıcı sayılar:
  - ortalama değişim 0–12 ay **−0,061 mm**;
  - ortalama değişim 12–48 ay **−0,347 mm**;
  - 12–48 ayda 0,7 mm'den fazla daralan dizlerin oranı **%20,8** (Parça 2'nin 0–48 ay olayında %24,6).
- **Görülmeyenler:**
  - hiçbir 12. ay görüntüsü;
  - 12. ay görüntülerinde CNN ya da geleneksel yöntem ölçümü;
  - herhangi bir özellik ile sonuç arasındaki ilişki.

## 5. Veri

- **Kohort:** Parça 2 kohortu (`data/processed/part2_cohort.csv`): 4.881 diz, 2.826 hasta.
  - Train, val ve test grupları Parça 1 ve 2'deki gibi, hasta düzeyinde.
- **Uzman okumaları:** `oai_kxrquantjsw01`, proje 16, medial minimum JSW (`mcmjsw`), OAI ham ölçeği.
  - E0, E12, E24 ve E48: V00, V01, V03 ve V06 okumaları.
  - `nommjsw = 1` olan okuma eksik sayılır.
  - E0 ve E48 Parça 2 kohortundan alınır.
- **12. ay görüntüleri:** NDA paketi 1251260 (`OAI12MonthImages`), 2.699 bilateral PA röntgen. Her görüntü, uzmanın 12. ay okumasındaki barkodla aynı görüntü.
- **Arşiv doğrulama:** Takip deneyindeki gibi (`scripts/03_verify_archives.py --visit V01`).
- **Kırpıntılar:** V00 ve V06'daki algoritmayla, parametreleri değiştirilmeden: 140 mm, 0,14 mm/piksel.
- **Taraf kontrolü:** "Hastanın sağ dizi görüntünün sol yarısında" kuralı, her üretici ve modaliteden örneklerle görsel olarak yeniden kontrol edilir.
- **Kırpma kontrolü:** V06'daki yöntemle:
  - otomatik işaretli kırpıntıların hepsi ve her üreticiden rastgele 32 kırpıntı görsel olarak kontrol edilir;
  - hatalı bulunan kırpıntı `crop_usable = False` olur.

## 6. Ölçek

- Değişim **OAI ham ölçeğinde** hesaplanır. Her ziyaret kendi oranıyla çevrilir: `ham = kırpıntı ölçeği × (impixsz / DICOM piksel aralığı)` (`kneeoa.takip.to_raw`).
- V01'deki oran, ölçümlere bakılmadan cihaz başına kontrol edilir ve raporlanır.
- `impixsz` ya da piksel aralığı eksik olan diz, o yöntemin değişim ölçümünden çıkar.

## 7. Ölçümler

**CNN** (Parça 1 modelleri, yeniden eğitim yok):
- Her diz iki ziyarette de **aynı modelle** ölçülür (`kneeoa.takip.model_sources`).
  - Train dizlerini, o dizi eğitimde görmemiş kat modeli ölçer.
  - Val ve test dizlerini tam model ölçer.
  - Böylece modele özgü sabit kayma değişimde birbirini götürür.
- C0, C12: medial minimum JSW, ham ölçek. **ΔC = C12 − C0.**
- **Etiketsiz kapı:** Uzman değerlerine bakılmadan, her 12. ay üreticisinde (üretici bilgisi olmayanlar tek grup) |C12 − C0|'ın ortancası 1,0 mm'yi geçmemeli. Geçerse taraf düzeni ve kırpıntılar yeniden kontrol edilir.

**Geleneksel yöntem** (makale tarifi):
- Takip deneyinin birincil hâli kullanılır:
  - Algoritma 3 kuralı açık;
  - 100 mm / 224 piksel;
  - referanslar train'den.
- Başlangıç ölçümleri `data/processed/takip_measurements.csv`'den alınır; 12. ay görüntüleri aynı ayarlarla ölçülür.
- T0, T12; **ΔT = T12 − T0.**

**Uzman:** ΔE = E12 − E0.

## 8. Sonuç (tahmin edilen şey)

- **Olay (12–48):** (E48 − E12) ≤ −0,7 mm.
  - Eşik, Parça 2'deki ve takipteki −0,7 mm ile aynı.
  - "Sonraki 3 yıl" bilerek seçildi: 0–12 ayın değişimi sonuca katılırsa tahmin edilen, cevabın bir parçası olur.
- **Duyarlılık sonucu, olay (24–48):** (E48 − E24) ≤ −0,7 mm.
  - 12. ay okumasını hiç içermez (bkz. §12).

## 9. Analiz kümeleri

- **Tahmin kümesi:** Kohort dizlerinden bunları taşıyanlar:
  - E12;
  - V00 ve V01'de kullanılabilir kırpıntı;
  - ΔC.
- Train / val / test ayrımı mevcut gruplarla aynı.
- Bütün tahmin modelleri **aynı dizlerde** kurulur ve karşılaştırılır.
- **Geleneksel alt kümesi:** Tahmin kümesinde ΔT'si olan dizler.
- **Ölçüm kümesi** (takip deneyindeki ana küme gibi): val + test dizleri; ΔC ve ΔE'si olanlar. Destekleyici küme: train dizleri.

## 10. Tahmin modelleri

- **Yordam:** Parça 2'nin yordamı aynen (`kneeoa.prognosis.select_and_predict`, ikili görev).
  - İki model türü: doğrusal ve gradyan artırma.
  - Train'de hasta gruplu 5 katlı ızgara ayarı.
  - Val AUC'sine göre tür seçimi; test bir kez tahmin edilir.
- **Başlangıç özellikleri:** Parça 2'deki gibi (`data/processed/part2_features.csv`).
  - **A:** klinik.
  - **B:** A + uzmanın başlangıç okumaları.
  - **G:** başlangıç görüntüsünden CNN özellikleri.
- **Modeller:**

| Ad | Özellikler |
|---|---|
| B | B |
| B + ΔC | B + CNN'in 0–12 ay değişimi |
| B + ΔE | B + uzmanın 0–12 ay değişimi |
| B + ΔT | B + geleneksel yöntemin 0–12 ay değişimi (geleneksel alt kümesinde kurulur) |
| A+G | A + G (uzmansız, tamamen otomatik) |
| A+G + ΔC | A + G + ΔC (tamamen otomatik) |

- **Alt kümeler** (benim kararım):
  - B + ΔT yalnızca geleneksel alt kümesinin train dizleriyle kurulur. Geleneksel karşılaştırmalarında B ile B + ΔC için ana modellerin bu alt kümedeki test tahminleri kullanılır.
  - Olay (24–48) için B, B + ΔC ve B + ΔE, tahmin kümesinde E24'ü olan dizlerle yeniden kurulur.
  - G özellikleri Parça 2'deki gibi: train dizlerinde kat modellerinden, val ve test dizlerinde tam modelden.
- **Neden B ana kıyas?** En sıkı kıyas bu: başlangıçta bilinen her şey, uzman okumaları dahil.
  - Parça 2'de başlangıç görüntüsünün CNN özellikleri B'ye bir şey katmadı (ΔAUC ≈ 0).
  - Burada ΔC bir katkı yaparsa, katkı **takip görüntüsündeki değişimden** geliyor demektir.

## 11. Birincil sonuç ve başarı ölçütü (ön kayıt)

- **Birincil sonuç:** Test, tahmin kümesi: AUC(B + ΔC) − AUC(B), olay (12–48).
  - Hasta düzeyinde eşleştirilmiş bootstrap, 2.000 tekrar, tohum 2026 (`kneeoa.metrics.paired_bootstrap`).
- **Karar cümleleri:**
  - %95 güven aralığı tamamen 0'ın üstündeyse → **"CNN'in ilk yıl ölçtüğü değişim, sonraki 3 yıldaki ilerlemenin tahminine, başlangıçta bilinenlerin ötesinde katkı sağlıyor."**
  - Aralık 0'ı içeriyorsa → **"Bu veride CNN'in ilk yıl değişim ölçümünün ek katkısı gösterilemedi."**
  - Aralık tamamen 0'ın altındaysa → **"Bu veride CNN'in ilk yıl değişim ölçümünün ek katkısı gösterilemedi; B + ΔC, B'den anlamlı ölçüde kötü."**
- Her durum olduğu gibi raporlanır.

**İkincil sonuçlar** (tanımlayıcı, anlamlılık iddiası yok; hepsi testte, güven aralığıyla):

1. **Uzmanla kıyas:**
   - AUC(B + ΔE) − AUC(B);
   - AUC(B + ΔC) − AUC(B + ΔE).
2. **Duyarlılık sonucu**, olay (24–48): B, B + ΔC ve B + ΔE için aynı farklar. CNN ile uzmanın daha adil kıyası bu (§12).
3. **Tamamen otomatik yol:** AUC(A+G + ΔC) − AUC(A+G).
4. **Geleneksel yöntem** (geleneksel alt kümesinde):
   - AUC(B + ΔT) − AUC(B);
   - AUC(B + ΔC) − AUC(B + ΔT).
5. **0–12 ay değişiminin ölçümü** (ölçüm kümesi, takip deneyinin ölçütleriyle):
   - ΔC ve ΔT'nin ΔE ile uyumu: MAE_Δ, CCC_Δ, Bland–Altman;
   - SRM: ortalama Δ / SS(Δ);
   - kafa kafaya MAE_Δ(CNN) − MAE_Δ(geleneksel), ΔC ve ΔT'nin ikisi de olan dizlerde, güven aralığıyla;
   - 12. ay tek seferlik doğruluk: C12 ve T12'nin E12 ile uyumu.
6. **Kapsam:** Her adımda çıkan dizlerin sayısı ve nedeni.

## 12. Önceden bilinen sınırlılıklar

- **Ortak 12. ay görüntüsü.** C12 ve E12 aynı görüntüden ölçülüyor; sonuç da E12'yi içeriyor.
  - Görüntüdeki konumlanma gürültüsü ΔC'yi bir yönde, sonucu ters yönde etkiler. Bu, ΔC'nin katkısını **küçük gösterme** yönünde bir yanlılık yaratır; yani birincil sonuç için temkinli.
  - ΔE'de aynı okuma hem tahminde hem sonuçta var; bu yanlılık orada daha güçlü. Bu yüzden ikincil 1'deki CNN–uzman kıyası CNN'in lehine kayık olabilir.
  - Daha adil kıyas, 12. ay okumasını içermeyen duyarlılık sonucudur (ikincil 2).
  - > **2026-11-02 düzeltmesi (sonuçlar görüldükten sonra; yukarıdaki metin silinmedi):** "Temkinli" akıl yürütmesi yanlıştı. Ortak görüntü, ΔC ile sonuç arasında **ters yönlü** bir ilişki yaratır ve AUC ters yönlü ilişkiyi de katkı sayar. Yani bu yanlılık birincil sonucu küçültmez, büyütebilir. Sonradan yapılan yön analizi (`reports/erken_ilerleme.md`) bunu doğruladı. Birincil sonuç ve karar cümlesi ön kayıttaki gibi raporlandı; yorum `docs/research_log.md`'de.
- **İlk yıldaki değişim küçük** (ortalama −0,06 mm), CNN'in tek ölçüm hatası ise yaklaşık 0,18 mm. Sinyal zayıf olabilir; birincil sonucun "gösterilemedi" çıkması mümkün.
- **Eşik süresi:** −0,7 mm eşiği burada 3 yıl için kullanılıyor (Parça 2'de 4 yıl).
- **Test kümesinin yeniden kullanımı:** Parça 2 test dizleri daha önce Parça 2'de, takipte ve güvensizlik skorunda kullanıldı.
  - Burada yeni bir soru soruluyor (yeni sonuç ve yeni özellik).
  - Bütün seçimler train ve val'de yapılıyor; test bir kez değerlendiriliyor.
- **Eksikler:** 127 hastanın 12. ay görüntüsü yok; bazı dizlerin 12. ay okuması yok. Çıkanlar raporlanır.
- **Geleneksel yöntem:** Kapsamı sınırlı (takipte val + test dizlerinin yaklaşık %71'i). Karşılaştırması yalnızca alt kümede yapılabiliyor.
- **Genellenebilirlik:** Sonuçlar OAI içi. 12. ay cihazları başlangıçtakilerle aynı; yeni cihaz testi yok.

## 13. Çıktılar

- **Betikler:**
  - Mevcut veri betikleri `--visit V01` ile: 03, 05, 08, 09, 10.
  - 20, `images_v01.csv` üretecek şekilde.
  - Yeni: `scripts/26_erken_measure.py` → `data/processed/erken_measurements.csv`.
  - Yeni: `scripts/27_erken_evaluate.py` → `reports/erken_ilerleme.md` ve şekiller (ROC eğrileri, ΔC–ΔE saçılım grafiği).
- **Kod:** Sonuç ve özellik kurma ile karar cümleleri `kneeoa/erken.py`'de; testleri önce yazılır.
- `docs/research_log.md` her adımda güncellenir.

## 14. Kimin kararı

- **Kullanıcının:**
  - deneyin kendisi;
  - 12. ay röntgenlerinin bütün kohort için indirilmesi;
  - makaledeki yeri ve geleneksel yöntemle karşılaştırma;
  - sonucun "sonraki 3 yıl" olması.
- **Benim:**
  - B'nin ana kıyas olması ve birincil sonucun AUC(B + ΔC) − AUC(B) seçilmesi;
  - olay eşiği (−0,7 mm);
  - 24–48 ay duyarlılık sonucu;
  - ikincil analizlerin listesi;
  - etiketsiz kapı;
  - kırpma kontrolünün örneklem büyüklüğü.
