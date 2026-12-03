# Daralmanın yeri: eklem boyunca 4 yıllık değişim profili

_`scripts/28_profil_evaluate.py` ile üretildi. Ön kayıt: `docs/design/2026-11-01-profil-daralma-tasarim.md` (profil değişimleri hesaplanmadan yazıldı). Ölçümler takip deneyinden (her diz iki ziyarette aynı modelle); yeniden eğitim ya da ayar yok. Değişimler OAI ham ölçeğinde._

## Tanımlar

- **Profil:** OAI'nin sabit konumlarındaki eklem aralığı: medialde 7 (`jsw150`…`jsw300`), lateralde 9 (`ljsw700`…`ljsw900`) konum.
- **Profil hatası:** konum başına |CNN Δ − uzman Δ|'nin ortalaması. **Tek ortalama hatası:** CNN'in o bölmedeki ortalama Δ'sı her konuma verildiğinde aynı hesap. Fark yalnızca **şekli** sınar.
- **İlerleme:** medial, uzmanın en dar nokta Δ'sı ≤ −0,7 mm; lateral, uzmanın lateral profil en küçük değerinin Δ'sı ≤ −0,7 mm.

## Birincil sonuç (val + test, medial ilerleyen dizler)

- 331 diz (261 hasta). Profil hatası **0.300 mm**, tek ortalama hatası **0.320 mm**.
- Fark **-0.020 mm**, %95 GA [-0.031, -0.010] (hasta düzeyinde bootstrap, 2000 tekrar).
- **Yorum: CNN, daralmanın medial eklem boyunca nerede olduğunu ölçebiliyor: konuma özgü değişimleri, tek bir ortalama değişimden daha doğru.**
- **Dikkat:** Kazanç küçük. CNN'in ortalama değişim profili uzmanınkinden daha düz ve bazı konumlarda sistematik sapmalı (aşağıdaki "Ortalama değişim profili" tablosu).

## Aynı test başka kümelerde (tanımlayıcı)

| Küme | Diz grubu | Diz | Profil hatası | Tek ortalama hatası | Fark | %95 GA |
|---|---|---|---|---|---|---|
| Medial, ilerleyen (birincil) | val + test | 331 | 0.300 | 0.320 | -0.020 | [-0.031, -0.010] |
| Medial, bütün dizler | val + test | 1403 | 0.237 | 0.261 | -0.024 | [-0.028, -0.019] |
| Medial, ilerlemeyen | val + test | 1072 | 0.218 | 0.243 | -0.025 | [-0.030, -0.020] |
| Lateral, lateral ilerleyen | val + test | 241 | 0.415 | 0.438 | -0.024 | [-0.042, -0.006] |
| Lateral, bütün dizler | val + test | 1179 | 0.322 | 0.353 | -0.030 | [-0.038, -0.023] |
| Medial, ilerleyen | train (kat modelleri) | 852 | 0.289 | 0.318 | -0.028 | [-0.034, -0.022] |

## En çok daralan konum (val + test, medial ilerleyen dizler)

- Uzman ile CNN'in en çok daralan konumu aynı: **%33.5** (şans düzeyi %17.8); en fazla bir konum farkla: **%57.7** (şans düzeyi %34.4); 331 diz.
- Şans düzeyi: iki konum birbirinden bağımsız olsaydı, her iki tarafın kendi konum sıklıklarından beklenen oran.

## Ortalama değişim profili (val + test)

| Diz grubu | Konum | Diz | Uzman ort. Δ | CNN ort. Δ | CNN − uzman |
|---|---|---|---|---|---|
| Medial, ilerleyen | `jsw150` | 331 | -1.379 | -1.342 | +0.037 |
| Medial, ilerleyen | `jsw175` | 331 | -1.362 | -1.331 | +0.031 |
| Medial, ilerleyen | `jsw200` | 331 | -1.340 | -1.341 | -0.001 |
| Medial, ilerleyen | `jsw225` | 331 | -1.296 | -1.367 | -0.071 |
| Medial, ilerleyen | `jsw250` | 331 | -1.248 | -1.405 | -0.157 |
| Medial, ilerleyen | `jsw275` | 331 | -1.185 | -1.446 | -0.261 |
| Medial, ilerleyen | `jsw300` | 331 | -1.114 | -1.442 | -0.328 |
| Medial, ilerlemeyen | `jsw150` | 1072 | -0.090 | -0.114 | -0.024 |
| Medial, ilerlemeyen | `jsw175` | 1072 | -0.119 | -0.133 | -0.014 |
| Medial, ilerlemeyen | `jsw200` | 1072 | -0.137 | -0.147 | -0.009 |
| Medial, ilerlemeyen | `jsw225` | 1072 | -0.148 | -0.181 | -0.032 |
| Medial, ilerlemeyen | `jsw250` | 1072 | -0.170 | -0.221 | -0.051 |
| Medial, ilerlemeyen | `jsw275` | 1072 | -0.183 | -0.269 | -0.086 |
| Medial, ilerlemeyen | `jsw300` | 1072 | -0.210 | -0.299 | -0.090 |
| Lateral, lateral ilerleyen | `ljsw700` | 241 | -1.322 | -1.257 | +0.065 |
| Lateral, lateral ilerleyen | `ljsw725` | 241 | -1.260 | -1.199 | +0.061 |
| Lateral, lateral ilerleyen | `ljsw750` | 241 | -1.208 | -1.151 | +0.056 |
| Lateral, lateral ilerleyen | `ljsw775` | 241 | -1.183 | -1.097 | +0.086 |
| Lateral, lateral ilerleyen | `ljsw800` | 241 | -1.147 | -1.034 | +0.114 |
| Lateral, lateral ilerleyen | `ljsw825` | 241 | -1.111 | -0.958 | +0.153 |
| Lateral, lateral ilerleyen | `ljsw850` | 241 | -1.099 | -0.941 | +0.158 |
| Lateral, lateral ilerleyen | `ljsw875` | 241 | -1.140 | -0.957 | +0.183 |
| Lateral, lateral ilerleyen | `ljsw900` | 241 | -1.157 | -0.966 | +0.191 |

- Medial ilerleyen dizlerde ortalama Δ, `jsw150`'dan `jsw300`'e uzmanda +0.265 mm, CNN'de -0.100 mm değişiyor (pozitif: `jsw300`'de `jsw150`'ye göre daha az daralma).

## Konum başına uyum (val + test, tam profilli bütün dizler)

| Konum | Bölme | Diz | MAE_Δ (mm) | Sapma | CCC_Δ | SRM CNN | SRM uzman |
|---|---|---|---|---|---|---|---|
| `jsw150` | medial | 1403 | 0.193 | -0.010 | 0.941 | -0.515 | -0.486 |
| `jsw175` | medial | 1403 | 0.181 | -0.003 | 0.949 | -0.536 | -0.521 |
| `jsw200` | medial | 1403 | 0.184 | -0.007 | 0.948 | -0.549 | -0.542 |
| `jsw225` | medial | 1403 | 0.207 | -0.041 | 0.936 | -0.581 | -0.556 |
| `jsw250` | medial | 1403 | 0.244 | -0.076 | 0.909 | -0.611 | -0.578 |
| `jsw275` | medial | 1403 | 0.302 | -0.127 | 0.876 | -0.634 | -0.570 |
| `jsw300` | medial | 1403 | 0.349 | -0.146 | 0.848 | -0.623 | -0.543 |
| `ljsw700` | lateral | 1179 | 0.461 | -0.100 | 0.729 | -0.679 | -0.555 |
| `ljsw725` | lateral | 1179 | 0.372 | -0.048 | 0.765 | -0.623 | -0.551 |
| `ljsw750` | lateral | 1179 | 0.331 | -0.036 | 0.788 | -0.571 | -0.506 |
| `ljsw775` | lateral | 1179 | 0.294 | -0.020 | 0.816 | -0.501 | -0.454 |
| `ljsw800` | lateral | 1179 | 0.278 | +0.000 | 0.831 | -0.427 | -0.411 |
| `ljsw825` | lateral | 1179 | 0.266 | +0.013 | 0.845 | -0.359 | -0.353 |
| `ljsw850` | lateral | 1179 | 0.263 | +0.000 | 0.856 | -0.313 | -0.295 |
| `ljsw875` | lateral | 1179 | 0.286 | -0.005 | 0.851 | -0.292 | -0.268 |
| `ljsw900` | lateral | 1179 | 0.351 | -0.007 | 0.815 | -0.279 | -0.247 |

## Sınırlılıklar (ön kayıt §8)

- CNN'in konum tahminleri aynı ağın çıktıları ve birbirine bağlı; profil şeklinin bir kısmı CNN'in öğrendiği tipik şekilden gelebilir (bu yüzden en çok daralan konum için şans düzeyi verildi).
- Tek ortalama kıyası yalnızca şekli sınar; toplam daralmanın doğruluğu takip deneyinde ölçüldü.
- Uzmanın konum ölçümlerinin de okuma hatası var; konum başına değişim en dar nokta değişiminden daha gürültülü olabilir.
- val + test dizleri daha önce takip deneyinde ve güvensizlik skorunda kullanıldı; burada yeni bir soru soruldu.
- Makalenin geleneksel yöntemi profil ölçmediği için bu deneyde karşılaştırılamadı.
- Sonuçlar OAI içi.

![Ortalama değişim profili](figures/profil_degisim.png)

