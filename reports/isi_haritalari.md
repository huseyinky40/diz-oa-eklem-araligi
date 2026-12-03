# CNN nereye bakıyor? Isı haritaları (nitel)

_`scripts/33_isi_haritalari.py` ile üretildi. Tasarım: `docs/design/2026-11-02-ek-analizler-tasarim.md` (D). Tam modelin medial en dar nokta çıktısı için Grad-CAM (son evrişim bloğu); renk, bir bölgenin tahmini ne kadar güçlü etkilediğini gösterir (yönü değil). Görüntüde medial taraf sağdadır. Sayısal iddia yoktur._

- Örneklem önceden sabit: test dizlerinden her uzman KL derecesi için `knee_id` sırasına göre ilk 2 diz ve tam modelin en çok yanıldığı 3 diz.
- Başlıklar: uzmanın ve CNN'in medial en dar nokta ölçümü (kırpıntı ölçeği, mm).
- Görsel gözlem (2026-11-02, şekle bakılarak): haritalar hemen her dizde medial eklem aralığının üzerinde. En çok yanılınan 3 dizin 2'sinde pozisyonlama düzeneğinin metal cetveli eklemin hemen yanında ve ısı oraya taşıyor; cetvelin yakınlığı bir hata kaynağı olabilir (yalnızca gözlem, sınanmadı).

![Isı haritaları](figures/isi_haritalari.png)

