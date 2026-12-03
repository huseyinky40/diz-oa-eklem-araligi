# Tasarım: Ek analizler — değişim güvensizliği, ağrı bağlantısı, KL/JSN derecesi, ısı haritaları

Durum: **ön kayıt — A, B ve C'nin sonuçları hesaplanmadan ve görülmeden yazıldı** · Tarih: 2026-11-02

- Kullanıcı dört analizi istedi ("2 hariç hepsini yapalım"): (A) değişim için güvensizlik skoru, (B) ağrıyla bağlantı, (C) makalenin kendi ölçütleriyle (KL ve JSN derecesi) karşılaştırma, (D) ısı haritaları.
- Ayrıntılar benim kararlarım. Sonuçlar görüldükten sonra bir karar değişirse, tarih ve gerekçesiyle `docs/research_log.md`'ye yazılır; ilk hâli silinmez.
- Bu belgeden önce görülenler: yalnızca veri kapsamı ve sütun adları (WOMAC ağrısı V00 ve V06'da diz başına var; OAI'de `side` 1 = sağ, 2 = sol). A, B, C için hiçbir sonuç hesaplanmadı.
- Ortak kurallar: CNN yeniden eğitilmez; hiçbir eşik ya da seçim test sonucuna bakılarak yapılmaz; güven aralıkları hasta düzeyinde bootstrap, 2.000 tekrar, tohum 2026; sonuçlar olduğu gibi raporlanır.

---

## A. Değişim için "emin değilim" skoru

**Soru:** 6 modelin 4 yıllık değişim üzerindeki anlaşmazlığı, tam modelin hatalı değişim ölçümlerini ayırt ediyor mu?

- **Veri:** `data/processed/reliability_preds.csv` (6 modelin V00 ve V06 ölçümleri, val + test dizleri) ve `takip_measurements.csv` (ölçek girdileri, uzman Δ).
- **Model başına değişim:** Δ_k = ham(V06_k) − ham(V00_k), her ziyaret kendi `impixsz / piksel aralığı` oranıyla. Modele özgü sabit kayma değişimde birbirini götürür.
- **Skor u_Δ:** 6 modelin Δ_k değerlerinin standart sapması (ddof = 1).
- **Hata e_Δ:** |Δ_tam model − Δ_uzman|.
- **Eşik τ_Δ:** val dizlerindeki u_Δ'nın %95'lik dilimi. u_Δ > τ_Δ → "emin değilim".
- **Birincil sonuç (test):** MAE_Δ(işaretli) − MAE_Δ(işaretsiz).
  - Aralık tamamen 0'ın üstünde → **"Değişim güvensizlik skoru, CNN'in hatalı değişim ölçümlerini ayırt ediyor."**
  - 0'ı içeriyor → **"Bu veride değişim güvensizlik skorunun hatalı değişim ölçümlerini ayırt ettiği gösterilemedi."**
  - Tamamen 0'ın altında → aynı cümle, sonuna **"; işaretli dizlerin değişim hatası anlamlı ölçüde daha küçük."**
- **İkincil (tanımlayıcı, test):** Spearman(u_Δ, e_Δ); u_Δ'nın e_Δ > 0,5 mm dizleri ayırt etme AUC'si; risk–kapsam (%0, 1, 2, 5, 10, 20); yakalama tablosu (önceki deneydeki gibi); u_Δ ile tek ziyaret skorlarının büyüğü arasındaki Spearman (yeni bilgi mi?).

## B. Ağrıyla bağlantı

**Soru:** CNN'in ölçtüğü 4 yıllık daralma, dizin ağrısındaki kötüleşmeyle geleneksel yöntemin ölçtüğünden daha güçlü mü ilişkili?

- **Veri:** Takip deneyinin dizleri ve ölçümleri; `oai_koos_womac01` diz başına WOMAC ağrı puanı (0–20; yüksek = kötü), V00 ve V06.
- **Ağrı değişimi:** ΔAğrı = ağrı(V06) − ağrı(V00).
- **Değişimler:** ΔJSW_CNN (tam model / kat modeli, takipteki gibi), ΔJSW_geleneksel (Algoritma 3 kuralı açık), ΔJSW_uzman. Hepsi ham ölçek.
- **İlişki ölçüsü:** r_m = −Spearman(ΔJSW_m, ΔAğrı). Pozitif = daha çok daralma, daha çok ağrı artışı.
- **Birincil sonuç:** val + test, iki yöntemin de ölçtüğü ve ağrı değişimi olan dizler: r_CNN − r_geleneksel.
  - Aralık tamamen 0'ın üstünde → **"CNN'in ölçtüğü daralma, ağrıdaki kötüleşmeyle geleneksel yöntemin ölçtüğünden daha güçlü ilişkili."**
  - 0'ı içeriyor → **"Bu veride CNN'in ölçtüğü daralmanın ağrıyla daha güçlü ilişkili olduğu gösterilemedi."**
  - Tamamen 0'ın altında → aynı cümle, sonuna **"; geleneksel yöntemin ölçtüğü daralma anlamlı ölçüde daha güçlü ilişkili."**
- **İkincil (tanımlayıcı):** r_uzman; r_CNN − r_uzman; aynı analiz train dizlerinde; **kişi içi karşılaştırma** (iki dizi de kümede olan hastalarda: iki diz arasındaki ΔJSW farkı ile ΔAğrı farkı arasındaki Spearman; kişiye özgü etkenleri dışarıda bırakır); ilerleyen ve ilerlemeyen dizlerde ortalama ΔAğrı (her yöntemin kendi −0,7 mm tanımıyla).
- **Önceden bilinen:** Röntgen ile ağrı arasındaki ilişki literatürde zayıftır; birincil sonucun "gösterilemedi" çıkması mümkün.

## C. Makalenin kendi ölçütleriyle karşılaştırma: JSN ve KL derecesi

Makale sonucunu JSN sınıfı (%88) ve KL doğruluğu (%72,27) olarak veriyor. Makalenin tarifi (makale metni, Denklem 2, Algoritma 6, Tablo 4) bizim geleneksel uygulamamıza eklenir.

**Referans değerler** (yalnızca train KL 0 dizlerinden, kırpıntı ölçeği):
- Medial: uzmanın `mcmjsw`'si; lateral: uzmanın lateral profilindeki en küçük değer (Parça 1'deki lateral referans).
- JSW_ort = ortalama; JSW_min = %5'lik dilim (makale "sağlıklı eklemin referans en küçük aralığı" diyor; aykırı değerlere dayanıklı olması için en küçük değer yerine %5'lik dilim, benim kararım).

**JSN yüzdesi (Denklem 2):** JSW < JSW_min ise 100 × (JSW_min − JSW) / JSW_ort, değilse 0; [0, 100] aralığına kırpılır. Her bölme kendi referansıyla. Dizin JSN yüzdesi = medial ve lateralin büyüğü (lateral yoksa medial; medial yoksa derecelenemez).

**JSN sınıfı (makale):** 0 = %0; 1 = %0–25; 2 = %25–50; 3 = %50–75; 4 = %75'in üstü.

**Araeklem osteofiti (Algoritma 6, bizim uygulamamız):** r4–r5 bölgelerindeki tibia kenarı profili üzerinde:
- tepe = yönün yukarıdan aşağıya keskin döndüğü nokta;
- tepeden iki yana, tepeye göre eğim 1'in altına düşene kadar ilerlenir; iki yandaki yükseklik farklarının küçüğü = yükseklik;
- iki yanda da eğim > 1 ve yükseklik > referans boşluk / 3 ise osteofit;
- femur ve tibia kenarı birleşmişse (en fazla birkaç piksel) o bölge de osteofit sayılır.

**KL (Tablo 4):**
- JSN bandı b: %25'in altı → 1, %25–50 → 2, %50–75 → 3, %75'in üstü → 4.
- Gereken osteofit: derece 1 → 0, 2 → 1, 3 → 2, 4 → 2.
- KL = b'yi aşmayan ve osteofit şartını sağlayan en yüksek derece; JSN %100 ise 4.
- Tablo her durumu kapsamıyor; bu "en yüksek sağlanan derece" kuralı benim kararım. Makale KL 0 üretmiyor ve 1–4'ü değerlendiriyor.

**CNN tarafı (yeniden eğitim yok):**
- JSN: CNN'in medial ve lateral mm tahminleri aynı formülle → JSN sınıfı.
- KL: tam modelin 512 boyutlu özellikleri ve 17 mm tahmini üzerinde çok sınıflı lojistik regresyon (standartlaştırma + L2).
  - Train dizlerinde, KL 1–4 ile eğitilir; C ∈ {0,01; 0,1; 1; 10}, val doğruluğuna göre seçilir; test bir kez.
  - Not: tam model train dizlerini eğitimde gördü; sınıflandırıcı train'de iyimser özelliklerle eğitiliyor. Test dizleri temiz.

**Birincil sonuç (C):**
- Küme: test, uzman KL 1–4, makale yönteminin derecelendirebildiği dizler.
- Ölçü: doğruluk(CNN-KL) − doğruluk(makale-KL); hasta düzeyinde eşleştirilmiş bootstrap.
- Karar cümleleri:
  - Aralık tamamen 0'ın üstünde → **"CNN tabanlı KL derecelemesi, makalenin kural tabanlı derecelemesinden daha doğru."**
  - 0'ı içeriyor → **"Bu veride CNN tabanlı KL derecelemesinin daha doğru olduğu gösterilemedi."**
  - Tamamen 0'ın altında → aynı cümle, sonuna **"; makalenin derecelemesi anlamlı ölçüde daha doğru."**

**İkincil (C, tanımlayıcı, test):**
- JSN sınıfı doğruluğu ve ağırlıklı kappa (makale yöntemi ile CNN; referans = uzmanın mm'sinden aynı formülle hesaplanan sınıf).
- KL karışıklık matrisleri; derece başına doğruluk.
- KL 0–4 için CNN sınıflandırıcısı (aynı yöntem, 0–4 ile eğitilmiş).
- Makale yönteminin kapsamı (derecelendiremediği diz oranı).
- Osteofit sayısının uzman KL'sine göre dağılımı.
- OAI'nin uzman OARSI medial JSN derecesi (`xrjsm`, 0–3) ile Spearman: makale JSN yüzdesi ve CNN JSN yüzdesi.

**Önceden bilinen sınırlılıklar (C):**
- OAI'de araeklem osteofiti için referans yok; osteofit tespiti doğrudan doğrulanamaz.
- Algoritma 6 makalede ayrıntısız; uygulamamız yorum içerir.
- Makalenin %72,27'si 450 seçilmiş görüntüde (Chen 2018 veri seti); bizim sonucumuz seçilmemiş OAI test dizlerinde. Sayılar doğrudan kıyaslanmaz; asıl kıyas aynı dizlerde iki yöntem.

## D. Isı haritaları (nitel)

- Tam modelin `mcmjsw` çıktısı için Grad-CAM (son evrişim bloğu).
- Örneklem önceden sabit: test dizlerinden her uzman KL derecesinden `knee_id` sırasına göre ilk 2 diz + tam modelin `mcmjsw` hatası en büyük 3 diz.
- Çıktı yalnızca şekil; sayısal iddia yok.

## Çıktılar

- **Kod (testler önce):**
  - `kneeoa/reliability.py` (A'nın karar cümlesi);
  - `kneeoa/agri.py` (B);
  - `kneeoa/traditional/kl.py` (C: JSN yüzdesi, sınıf, Algoritma 6, Tablo 4).
- **Betikler:**
  - `scripts/29_degisim_guvenilirlik.py`;
  - `scripts/30_agri_baglanti.py`;
  - `scripts/31_kl_jsn_measure.py` ve `scripts/32_kl_jsn_evaluate.py`;
  - `scripts/33_isi_haritalari.py`.
- **Raporlar:** `reports/degisim_guvenilirlik.md`, `reports/agri_baglanti.md`, `reports/kl_jsn_karsilastirma.md`, `reports/isi_haritalari.md`.
- `docs/research_log.md` güncellenir.
