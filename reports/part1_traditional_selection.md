# Parça 1 — Geleneksel yöntem (makale hattı): yapılandırma seçimi

_`scripts/13_traditional_jsw.py` ile üretildi. Bu rapor yalnızca doğrulama (val) kümesini kullanır; test ölçümleri seçilen yapılandırmayla yazıldı, test metriği burada hesaplanmadı._

## Sabitler (train kümesinden)

- `gap_benchmark` = train KL 0 dizlerinde OAI `mcmjsw` (kırpıntı ölçeği) medyanı: **4.614 mm** (n = 950)
- Şablon: train KL 0 dizlerinden `knee_id` sırasına göre ilk 50 dizin, yönlendirilmiş kırpıntısının merkezindeki 24 × 30 mm (genişlik × yükseklik) interkondiler kutunun ortalaması

## Seçim kuralı

1. Bir yapılandırma, val dizlerinin en az **%50**'inde medial JSW ölçebiliyorsa aday olur. Dizlerin çoğunu ölçemeyen bir yöntem kullanılabilir bir ölçüm yöntemi değildir; az sayıdaki kolay dizde düşük hata vermesi yanıltıcıdır.
2. Adaylar, **hepsinin ölçebildiği ortak dizlerde** medial MAE ile karşılaştırılır (hiçbiri zor dizleri atlayarak kazanamasın diye). En düşük MAE seçilir.

_Not (kayıt): bu kuralın ilk sürümünde eşik yoktu ve ortak küme dört yapılandırmanın hepsinden hesaplanıyordu. Kapsamı %4 olan bir yapılandırma ortak kümeyi 22 dize indirdi ve kapsamı %11,8 olan 140 mm / 224 px seçildi. Bu sonuç ve onunla yapılan test ölçümü `reports/archive/` ve `data/processed/archive/` altında saklandı, kullanılmıyor._

## Val sonuçları (medial minimum JSW, mm)

| Görüş alanı (mm) | Girdi (px) | Medial kapsam | Ölçülen | MAE (kendi) | Sapma (kendi) | Aday | Ortak küme | MAE (ortak) |
|---|---|---|---|---|---|---|---|---|
| 100 | 224 | 82.3% | 752 | 1.178 | -0.988 | evet | 427 | 1.141 |
| 100 | 1000 | 50.8% | 464 | 1.826 | -1.754 | evet | 427 | 1.868 |
| 140 | 224 | 11.8% | 108 | 0.982 | -0.900 | hayır | — | — |
| 140 | 1000 | 4.4% | 40 | 2.106 | -2.039 | hayır | — | — |

**Seçilen:** görüş alanı 100 mm, 224 px girdi (0.4464 mm/px).

Eşiğe duyarlılık: %12 → 100 mm / 224 px; %30 → 100 mm / 224 px; %50 → 100 mm / 224 px; %60 → 100 mm / 224 px; %80 → 100 mm / 224 px. Seçim eşikten bağımsız.

## Seçilen yapılandırmanın KL derecesine göre davranışı (val)

| KL | Diz | Medial kapsam | MAE (mm) | Sapma (mm) |
|---|---|---|---|---|
| 0 | 193 | 87.0% | 1.20 | -1.19 |
| 1 | 136 | 87.5% | 1.28 | -1.21 |
| 2 | 356 | 86.2% | 1.17 | -1.06 |
| 3 | 188 | 72.9% | 0.99 | -0.59 |
| 4 | 41 | 51.2% | 1.81 | +0.26 |

**Değerlendirme:**
- Yöntem dizlerin %18'ini ölçemiyor ve bunlar daralmış dizlerde yoğunlaşıyor (ölçülemeyenlerin OAI `mcmjsw` ortalaması 3.32 mm, ölçülenlerin 4.22 mm; KL 3–4'te kapsam düşüyor). Bu yüzden kendi MAE'si iyimserdir.
- Ölçtüğü dizlerde sistematik olarak dar ölçüyor (ortalama sapma -0.99 mm); OAI ile korelasyon r = 0.51. Olası nedenler: sütunlar boyunca alınan minimum, tek bir hatalı kenar çiftine çok duyarlı; DexiNed'in kenar kalınlığı 224 px'te (0,45 mm/px) birkaç piksel.
- Görev 7'deki karşılaştırma bu yüzden iki şekilde raporlanacak: (a) iki yöntemin de ölçtüğü test dizlerinde eşleştirilmiş karşılaştırma, (b) CNN'in tüm test dizlerindeki sonucu ve geleneksel yöntemin kapsamı.

## Makalede açık kalan noktalar ve verdiğim kararlar

- **DexiNed:** kornia 0.8.1 portu, BIPED epoch-10 ağırlıkları, resmi test betiğindeki son işlem (sigmoid → 0–255 min-max → ters çevirme); eşik 100 altı = kenar.
- **Görüş alanı:** makale 224 × 224 diz görüntüleri kullanıyor (Chen 2018). Bizim kırpıntılarımız 140 mm; bu genişlikte Algoritma 1'in w/8 kuralı bölgeleri kemiğin dışına taşıyor. Bu yüzden merkezdeki 100 mm'lik alan da denendi; seçim yukarıdaki kuralla yapıldı.
- **Şablon boyutu:** plandaki 70 × 30 mm kutu yerine interkondiler bölgeyi kapsayan 24 × 30 mm kutu (ROI = interkondiler bölge; makale ROI'yi r4–r5 olarak ikiye bölüyor).
- **Kenar noktası:** bir sütunda, ROI satırları içindeki dikey kenar piksel grubunun orta satırı.
- **Bağlantı:** komşu sütunda en fazla 2 satır kayma (8-komşuluk); bölgeye göre beklenen eğim (r1/r8 iner, r2/r7 düz, r3/r6 çıkar) en yakın aday seçiminde kullanılır.
- **Algoritma 2 (başlangıç):** dış bölgede (r1 / r8), aralarında en çok 2·gap_benchmark olan ve ikisi de en az yarım bölge genişliği boyunca bağlı kalan iki ardışık kenar.
- **Algoritma 3–4:** eksik parça yalnızca aynı bölgenin sonuna kadar aranır; bulunan nokta son noktadan en çok gap_allowed = gap_benchmark / 2 uzakta olmalı; r2/r7'de sabit, diğer bölgelerde doğrusal doldurma.
- **Femur ≠ tibia:** iki kenar aynı kenar çizgisine düşemez; aralarında en az 2 satır olmalı (DexiNed'in kalın / çift kenarı femur ve tibia diye iki kez sayılmasın).
- **Yeniden başlatma:** Algoritma 4 devam noktası bulamazsa (iki kenar birleşmiş, yani eklem aralığı çözünürlüğün altında), o sütunlar boş bırakılır ve içeride yeni bir başlangıç çifti aranır. Bu sütunlara tahmini genişlik verilmez; bu, çok dar eklemlerde minimumun olduğundan büyük çıkmasına yol açabilir.
- **Medial / lateral minimum:** kırpıntılar medial sağda olacak şekilde yönlendirildi; medial = r6–r8, lateral = r1–r3 sütunlarındaki en küçük tibia − femur farkı × mm/px. Hiç sütun izlenemezse NaN (kapsam olarak raporlanır).
- **Ölçek:** OAI hedefleri kırpıntı ölçeğinde (`jsw_labels_v00.csv`, `mcmjsw`).

