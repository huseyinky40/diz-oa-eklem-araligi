# Parça 1 — Etiketler ve ölçek kontrolü

_`scripts/12_build_jsw_labels.py` ile üretildi._

## Ölçek kontrolü

- `impixsz / native_spacing_mm`: medyan **1.0000**, %5–%95: 1.0000–1.1161 (n = 6199)
- `impixsz` eksik olduğu için hedefleri maskelenen diz: 21
- Kural: hedefler = ham OAI değeri × (`native_spacing_mm / impixsz`). Ham değerler `raw_*` sütunlarında.

## Etiket sayıları (maske = 1)

| Hedef | Toplam | Eğitim | Doğrulama | Test |
|---|---|---|---|---|
| `mcmjsw` | 6136 | 4317 | 914 | 905 |
| `jsw150` | 6078 | 4283 | 908 | 887 |
| `jsw175` | 6098 | 4293 | 909 | 896 |
| `jsw200` | 6122 | 4309 | 912 | 901 |
| `jsw225` | 6130 | 4314 | 914 | 902 |
| `jsw250` | 6134 | 4316 | 914 | 904 |
| `jsw275` | 6132 | 4313 | 914 | 905 |
| `jsw300` | 6134 | 4315 | 914 | 905 |
| `ljsw700` | 5879 | 4133 | 880 | 866 |
| `ljsw725` | 5936 | 4176 | 888 | 872 |
| `ljsw750` | 6008 | 4222 | 900 | 886 |
| `ljsw775` | 6028 | 4239 | 901 | 888 |
| `ljsw800` | 5999 | 4223 | 890 | 886 |
| `ljsw825` | 5926 | 4172 | 879 | 875 |
| `ljsw850` | 5805 | 4098 | 853 | 854 |
| `ljsw875` | 5643 | 3982 | 828 | 833 |
| `ljsw900` | 5526 | 3895 | 811 | 820 |

- Kemik kemiğe (`mjswbb = 1`, mJSW = 0 geçerli değer): 80 diz
- Ölçülemedi (`nommjsw = 1`, maskelendi): 22 diz
- Tam medial profil: 6075; tam lateral profil: 5362

## JSW profil konumlarının tanımı (NDA veri sözlüğü)

- `cfwdth`: Width of femoral condyles used to define x=1.0 (mm)
- `xmjsw`: X coordinate of minimum JSW
- `jsw150`: Medial JSW at x=0.150 (mm)
- `jsw300`: Medial JSW at x=0.300 (mm)
- `ljsw700`: Lateral JSW at x=0.700 (mm)
- `ljsw900`: Lateral JSW at x=0.900 (mm)
- `impixsz`: Pixel size used for conversion from pixel units to millimeters (uncorrected for magnification of knee) (mm)

Sözlük, x = 1,0'ı femoral kondil genişliğiyle tanımlıyor; x = 0'ın hangi kenar olduğu sözlükte açıkça yazmıyor. Planın karşılaştırmaları yalnızca minimumlar ve doğrudan OAI hedefleri üzerinden yapıldığı için bu belirsizlik sonuçları etkilemez.
