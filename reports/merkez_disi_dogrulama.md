# Merkez dışı doğrulama: CNN, hiç görmediği OAI merkezinde de doğru ölçüyor mu?

_`scripts/34_merkez_disi_egitim.py` ve `scripts/35_merkez_disi_degerlendirme.py` ile üretildi. Ön kayıt: `docs/design/2026-11-02-merkez-disi-dogrulama-tasarim.md` (modeller eğitilmeden yazıldı). Her merkez için bir CNN, o merkezin hiçbir dizini görmeden (eğitim ve erken durdurma dahil) Parça 1 ayarlarıyla eğitildi._

## Modeller

| Dışarıda bırakılan merkez | Seçilen epok | Koşulan epok | Val `mcmjsw` MAE (diğer merkezler) |
|---|---|---|---|
| A | 6 | 11 | 0.319 |
| B | 4 | 9 | 0.282 |
| C | 8 | 13 | 0.227 |
| D | 16 | 21 | 0.208 |
| E | 6 | 11 | 0.221 |

## Birincil sonuç (Parça 1 test dizleri, medial)

- 905 diz (510 hasta). Her dizi, kendi merkezini hiç görmemiş model ölçtü.
- MAE: tam model (bütün merkezleri gördü) **0.185 mm**; görmediği merkez modeli **0.259 mm**.
- Fark **+0.074 mm**, %95 GA [+0.058, +0.090]; kabul edilebilir kayıp payı 0.05 mm (hasta düzeyinde bootstrap, 2000 tekrar).
- **Yorum: CNN, eğitimde görmediği merkezlerde anlamlı ölçüde daha kötü ölçüyor (kayıp 0,05 mm'den fazla).**
- **Dikkat:** Fark-içinde-fark +0.003 mm [-0.010, +0.016]: merkez dışı modeller gördükleri merkezlerin dizlerinde de benzer ölçüde kötü. Kaybın büyük bölümü merkezi görmemekten değil, daha az veriyle eğitilmiş ve daha erken durmuş modellerden geliyor. Merkez başına dökümde merkeze özgü belirgin kayıp yalnızca B'de (röntgenlerinin çoğu film taraması).

## Merkez başına (test)

| Merkez | Diz | MAE tam model | MAE görmediği merkez | Fark | %95 GA |
|---|---|---|---|---|---|
| A | 134 | 0.174 | 0.246 | +0.072 | [+0.039, +0.106] |
| B | 184 | 0.174 | 0.345 | +0.170 | [+0.129, +0.214] |
| C | 231 | 0.193 | 0.245 | +0.052 | [+0.021, +0.081] |
| D | 241 | 0.181 | 0.228 | +0.046 | [+0.023, +0.073] |
| E | 115 | 0.208 | 0.235 | +0.027 | [-0.013, +0.067] |

## İkincil sonuçlar (tanımlayıcı)

- **Makaleyle kıyas** (748 test dizi, iki yöntemin de ölçtüğü): görmediği merkez modeli 0.246 mm, geleneksel yöntem (Alg. 3) 1.007 mm; fark -0.761 mm [-0.826, -0.696].
- **Veri miktarı etkisi ayrıldığında** (fark-içinde-fark; görmediği merkez − gördüğü merkezler, her test dizi için 5 model): +0.003 mm [-0.010, +0.016]. Pozitif değer, kaybın daha az veriden değil merkezi görmemekten geldiğini gösterir.
- **Merkez başına fark-içinde-fark** (sonradan eklenen döküm, 2026-11-02; aynı merkezin test dizlerinde, o merkezi görmemiş model ile gören 4 model karşılaştırılır; dizlerin zorluğu ve veri miktarı sabit): A +0.027 [-0.002, +0.059]; B +0.084 [+0.050, +0.121]; C -0.038 [-0.065, -0.012]; D -0.022 [-0.039, -0.004]; E -0.020 [-0.050, +0.008] mm.
- **Uyum** (görmediği merkez, test): CCC 0.959; Bland–Altman sapması -0.111 mm (sınırlar -0.780, +0.557).

### Görmediği merkezin bütün etiketli dizleri (train + val + test)

| Merkez | Diz | MAE görmediği merkez modeli |
|---|---|---|
| A | 953 | 0.248 |
| B | 1297 | 0.321 |
| C | 1701 | 0.238 |
| D | 1552 | 0.223 |
| E | 633 | 0.244 |
| hepsi | 6136 | 0.254 |

### Merkezlerin cihaz bileşimi (V00, hasta sayısı)

| Merkez | AGFA | Agfa-Gevaert AG | FUJI PHOTO FILM Co., ltd. | LS100 | Swissray | bilinmiyor |
|---|---|---|---|---|---|---|
| A | 0 | 1 | 0 | 1 | 544 | 0 |
| B | 0 | 0 | 0 | 510 | 0 | 230 |
| C | 0 | 962 | 0 | 0 | 0 | 0 |
| D | 857 | 0 | 0 | 0 | 0 | 0 |
| E | 0 | 0 | 151 | 148 | 0 | 59 |

## Sınırlılıklar (ön kayıt §7)

- 5 merkez de aynı OAI çekim protokolünü ve pozisyonlama düzeneğini kullandı; bu test "başka OAI merkezi" sorusunu cevaplar, "her hastane" sorusunu değil.
- Merkez dışı modeller train'in ~%80'iyle eğitildi; fark-içinde-fark bu etkiyi ayırmaya çalışır.
- E merkezi küçük; merkez başına güven aralıkları geniş.
- Her model bir kez eğitildi; MPS üzerinde eğitim tam tekrarlanabilir olmayabilir.
- Test dizleri daha önce Parça 1'de kullanıldı; burada yeni bir soru soruldu.

