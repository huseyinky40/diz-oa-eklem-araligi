# Tasarım: "Emin değilim" diyebilen CNN — güvensizlik skoru

Durum: **ön kayıt — 6 modelin val/test ölçümleri görülmeden yazıldı** · Tarih: 2026-11-01

- Kullanıcı fikri onayladı ("bunu yapalım, hemen başlayalım"); ayrıntıları bana bıraktı.
- Bu belgedeki ayrıntılar benim kararlarım. Sonuçlar görüldükten sonra bir karar değişirse, değişiklik tarihi ve gerekçesiyle `docs/research_log.md`'ye yazılır; ilk hâli silinmez.

İlgili belgeler: `reports/part1_jsw_measurement.md`, `reports/takip_change.md`, `docs/research_log.md`

---

## 1. Amaç

Parça 1'in CNN'i her dize bir mm değeri veriyor, ama ölçümünden ne kadar emin olduğunu söylemiyor. Kemik kemiğe dizlerde ortalama 1,1 mm yanılıyor ve bunu belli etmiyor.

**Soru:** Elimizdeki 6 eğitilmiş modelin (tam model ve kat 0–4) aynı dizi ölçerken birbirinden ne kadar ayrıştığı, **yeniden eğitim olmadan**, tam modelin hatalı ölçümlerini önceden ayırt edebilir mi?

## 2. Tanımlar

- **Ölçüm:** Raporlanan ölçüm, Parça 1'deki gibi **tam modelin** medial minimum JSW (`mcmjsw`) tahminidir; kırpıntı ölçeğinde. Yöntem değişmez.
- **Güvensizlik skoru (u):** 6 modelin aynı diz için `mcmjsw` tahminlerinin standart sapması (ddof = 1, mm).
- **Hata (e):** |tam model − uzman|.
  - V00'da uzman değeri Parça 1'deki kırpıntı ölçeğindeki `mcmjsw`.
  - V06'da OAI ham değeri, `ham = kırpıntı ölçeği × impixsz / piksel aralığı` ile aynı ölçeğe getirilir. V06'da bu oran 1,000.
- **İşaret:** u > τ ise diz "emin değilim" diye işaretlenir.
  - τ, **yalnızca val'den** belirlenir: val'deki etiketli dizlerin u değerlerinin **%95'lik dilimi**.
  - Bu %5 oranı önceden sabit; ayarlanmaz.

## 3. Hangi dizler? (dürüstlük)

- **Yalnızca val ve test dizleri.** Bu dizlerden 6 modelin hiçbiri öğrenmedi.
- Train dizleri kullanılmaz: her train dizi 6 modelden 5'inin eğitiminde yer aldı.
- **Seçimler:** τ ve diğer bütün seçimler val'de yapılır.
- **Test:** En sonda bir kez, bu belgedeki kurallarla değerlendirilir.
  - Test dizlerinin V00 görüntüleri daha önce Parça 1'de ve ek analizde kullanıldı. Burada yeni bir soru soruluyor ve hiçbir seçim test'e bakılarak yapılmıyor.
- **V06 görüntüleri:** Takip deneyinin val ve test kohort dizleri ikincil değerlendirmedir. Bu görüntülerin üçte ikisi, modellerin görmediği cihazlardan.

## 4. Birincil sonuç ve başarı ölçütü (ön kayıt)

- **Birincil sonuç:** Test, V00, medial etiketi olan dizlerde MAE(işaretli) − MAE(işaretsiz).
  - Hasta düzeyinde bootstrap, 2.000 tekrar, tohum 2026; hastalar yeniden örneklenir ve fark her örneklemde yeniden hesaplanır.
- **Başarı:** %95 güven aralığı tamamen 0'ın üstündeyse → **"Güvensizlik skoru, CNN'in hatalı ölçümlerini ayırt ediyor."**
- Aralık 0'ı içeriyorsa → **"Bu veride güvensizlik skorunun hatalı ölçümleri ayırt ettiği gösterilemedi."**
- Aralık tamamen 0'ın altındaysa → **"Bu veride güvensizlik skorunun hatalı ölçümleri ayırt ettiği gösterilemedi; işaretli dizlerin hatası anlamlı ölçüde daha küçük."**
- Her durum olduğu gibi raporlanır.

## 5. İkincil sonuçlar (tanımlayıcı, anlamlılık iddiası yok)

- **u ile e arasındaki ilişki:** Spearman korelasyonu, test V00.
- **Büyük hatayı yakalama:** u'nun "büyük hata" (e > 0,5 mm) dizlerini ayırt etme AUC'si, test V00.
- **Risk–kapsam eğrisi:** En güvensiz %0, %1, %2, %5, %10 ve %20 dizler uzmana bırakılırsa, kalan dizlerde MAE ne olur? (test V00)
- **Kemik kemiğe dizler** (test V00): u'larının test dağılımındaki yüzdelik yeri; kaçının işaretlendiği.
- **V06, val + test kohort dizleri:**
  - işaretlenme oranı, başlangıçta görülmüş ve görülmemiş üreticilerde ayrı ayrı;
  - MAE(işaretli) − MAE(işaretsiz).
- **6 modelin ortalaması (topluluk):** Ortalamanın tek başına tam modelden daha doğru olup olmadığı, test V00'da MAE olarak raporlanır. Tanımlayıcıdır; yöntem değişmez.
- **Tekrar üretilebilirlik kontrolü:** Tam modelin bu betikle yeniden hesaplanan V00 tahminleri, kayıtlı tahminlerle (`part1_cnn_preds.csv`) karşılaştırılır. Fark raporlanır.

## 6. Başarısızlık sayılacaklar

- τ'nun ya da herhangi bir eşiğin test sonucuna bakılarak seçilmesi.
- Train dizlerinin güvensizlik analizine girmesi.
- Modellerin yeniden eğitilmesi.
- Sentetik veri ya da çalıştırılmadan yazılmış sayılar.

## 7. Önceden bilinen sınırlılıklar

- Kat modelleri train'in %80'iyle eğitildi ve tam modelden biraz daha zayıf; ayrıca modele özgü sabit kaymaları var (Parça 2 incelemesi). Bu, u'ya bütün dizlerde ortak bir taban ekler. Sıralamanın bundan etkilenmemesi bekleniyor.
- 6 model aynı mimaride ve aynı veri havuzundan eğitildi. Hepsinin birlikte yanıldığı durumlarda u küçük kalır.
- Referans OAI uzmanının ölçümü ve kendi hatası var.

## 8. Çıktılar

- `kneeoa/reliability.py` ve testleri.
- `scripts/24_reliability_measure.py` → `data/processed/reliability_preds.csv`.
- `scripts/25_reliability_evaluate.py` → `reports/guvenilirlik_skoru.md` ve `reports/figures/guvenilirlik_{risk_kapsam,dagilim}.png`.
- `docs/research_log.md` her adımda güncellenir.
