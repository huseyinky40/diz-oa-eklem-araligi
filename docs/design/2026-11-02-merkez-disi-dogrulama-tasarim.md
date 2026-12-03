# Tasarım: Merkez dışı doğrulama — CNN, eğitimde hiç görmediği OAI merkezinde de doğru ölçüyor mu?

Durum: **ön kayıt — merkez dışı modeller eğitilmeden ve hiçbir sonuç görülmeden yazıldı** · Tarih: 2026-11-02

- Kullanıcı başka kurumların röntgenlerinde doğrulamayı sordu; gerçek dış veri ayrı başvuru ve "yalnızca NDA OAI" kuralının değişmesini gerektirdiği için OAI'nin 5 klinik merkezi arasında merkez dışı doğrulama önerildi. Kullanıcı onayladı ("artık ... geçelim").
- Ayrıntılar benim kararlarım. Sonuçlar görüldükten sonra bir karar değişirse tarih ve gerekçesiyle `docs/research_log.md`'ye yazılır; ilk hâli silinmez.
- Bu belgeden önce görülenler: yalnızca merkez sütunu (`oai_enrollee01.site`, A–E) ve Parça 1 bölmelerinde merkez başına diz sayıları (test: A 136, B 184, C 234, D 244, E 116).

## 1. Soru

Parça 1'in CNN'i 5 merkezin karışık verisiyle eğitildi ve aynı merkezlerin başka hastalarında test edildi. **Eğitimde hiç görmediği bir merkezin (kurumun) röntgenlerinde de aynı doğrulukta ölçüyor mu?**

## 2. Modeller (5 merkez dışı model)

- Her merkez s için bir model: Parça 1 **train** dizlerinden merkezi s olmayanlarla eğitilir.
- Erken durdurma, Parça 1 **val** dizlerinden merkezi s olmayanlarla yapılır. Merkez s, model seçimine de girmez.
- Mimari, ayarlar ve kayıp Parça 1'deki gibi (`kneeoa.jsw_model.DEFAULTS`, `fit`). Ayar araması yok.
- Kayıt: `data/models/jsw_cnn_loco/site_<s>.pt`. Parça 1 modellerine dokunulmaz.

## 3. Ölçümler

- Her merkez dışı model bütün etiketli V00 dizlerini ölçer.
- Bir diz için **görmediği merkez tahmini**: kendi merkezini dışarıda bırakan modelin tahmini.
- **Gördüğü merkez tahmini**: diğer 4 modelin tahminleri.
- Karşılaştırma için tam model (Parça 1, bütün merkezleri gördü): `data/processed/part1_cnn_preds.csv`.

## 4. Birincil sonuç ve başarı ölçütü (ön kayıt)

- **Küme:** Parça 1 test dizleri, medial etiketli (905 diz).
- **Birincil sonuç:** D = MAE(görmediği merkez modeli) − MAE(tam model); aynı dizler; medial en dar nokta (`mcmjsw`, kırpıntı ölçeği). Hasta düzeyinde eşleştirilmiş bootstrap, 2.000 tekrar, tohum 2026.
- **Kabul edilebilir kayıp payı: δ = 0,05 mm.**
  - Gerekçe: CNN'in hatasının (~0,18 mm) yaklaşık dörtte biri; CNN ile makale yöntemi arasındaki farkın (~0,8 mm) on altıda biri.
  - Sonuçlar görülmeden seçildi.
- **Karar cümleleri:**
  - %95 GA'nın üst sınırı < 0,05 → **"CNN, eğitimde hiç görmediği merkezlerde de neredeyse aynı doğrulukta ölçüyor (kayıp 0,05 mm'den az)."**
  - Alt sınır > 0,05 → **"CNN, eğitimde görmediği merkezlerde anlamlı ölçüde daha kötü ölçüyor (kayıp 0,05 mm'den fazla)."**
  - Diğer durumlar → **"Bu veride CNN'in görmediği merkezlerdeki kaybının 0,05 mm'den az olduğu gösterilemedi."**

## 5. İkincil sonuçlar (tanımlayıcı)

1. **Merkez başına D:** her merkezin test dizleri; diz sayısı, iki MAE, fark ve güven aralığı.
2. **Makaleyle kıyas:** görmediği merkez modeli ile geleneksel yöntem (Algoritma 3 kuralı açık, `part1_traditional_test_alg3.csv`). İkisinin de ölçtüğü test dizlerinde MAE farkı ve güven aralığı.
3. **Veri miktarı etkisinin ayrılması:** Merkez dışı modeller train'in ~%80'iyle eğitildi; kaybın bir kısmı daha az veriden gelebilir. Bu yüzden fark-içinde-fark hesaplanır:
   - [MAE(model) − MAE(tam)] görmediği merkezde − aynı fark gördüğü merkezlerde;
   - her test dizi için 5 merkez dışı modelin hepsi kullanılır;
   - hasta düzeyinde bootstrap.
4. **Uyum ölçüleri:** görmediği merkez tahminleri için CCC ve Bland–Altman sapması (test).
5. **Daha büyük küme:** görmediği merkez modelinin o merkezdeki bütün etiketli dizlerdeki (train, val ve test) MAE'si.
6. **Merkezlerin cihaz bileşimi:** merkez × üretici tablosu.

## 6. Başarısızlık sayılacaklar

- Merkez s'nin herhangi bir dizinin, s'yi dışarıda bırakan modelin eğitimine ya da erken durdurmasına girmesi.
- Ayarların ya da δ'nın sonuçlara bakılarak değiştirilmesi.
- Sentetik veri ya da çalıştırılmadan yazılmış sayılar.

## 7. Önceden bilinen sınırlılıklar

- 5 merkez de aynı OAI çekim protokolünü ve pozisyonlama düzeneğini kullandı. Bu test "başka OAI merkezi" sorusunu cevaplar, "her hastane" sorusunu değil.
- Merkez dışı modeller daha az veriyle eğitildi (ikincil 3 bu etkiyi ayırmaya çalışır).
- E merkezi küçük (116 test dizi); merkez başına güven aralıkları geniş olabilir.
- MPS üzerinde eğitim tam tekrarlanabilir olmayabilir; her model bir kez eğitilir.
- Test dizleri daha önce Parça 1'de kullanıldı; burada yeni bir soru soruluyor.

## 8. Çıktılar

- **Kod (testler önce):** `kneeoa/loco.py` (karar cümlesi, fark-içinde-fark).
- **Betikler:**
  - `scripts/34_merkez_disi_egitim.py` → modeller ve `data/processed/loco_preds.csv`;
  - `scripts/35_merkez_disi_degerlendirme.py` → `reports/merkez_disi_dogrulama.md`.
- `docs/research_log.md` ve README güncellenir.
