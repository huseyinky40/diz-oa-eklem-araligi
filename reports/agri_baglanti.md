# Ağrıyla bağlantı: 4 yıllık daralma ve WOMAC ağrısındaki değişim

_`scripts/30_agri_baglanti.py` ile üretildi. Ön kayıt: `docs/design/2026-11-02-ek-analizler-tasarim.md` (B; sonuçlar hesaplanmadan yazıldı). Ölçümler takip deneyinden; ağrı OAI WOMAC (diz başına, 0–20, yüksek = kötü)._

## Tanımlar

- **ΔAğrı:** 4. yıl − başlangıç WOMAC ağrısı. **ΔJSW:** 4 yıllık medial en dar nokta değişimi (ham ölçek).
- **r = −Spearman(ΔJSW, ΔAğrı):** pozitif = daha çok daralan dizde ağrı daha çok artıyor.

## Birincil sonuç (val + test)

- 1012 diz (678 hasta), iki yöntemin de ölçtüğü ve ağrı değişimi olan dizler.
- r_CNN = **0.039**, r_geleneksel = **-0.025**, aynı dizlerde r_uzman = 0.008.
- Fark **+0.064**, %95 GA [-0.012, +0.135] (hasta düzeyinde bootstrap, 2000 tekrar).
- **Yorum: Bu veride CNN'in ölçtüğü daralmanın ağrıyla daha güçlü ilişkili olduğu gösterilemedi.**

## İkincil sonuçlar (tanımlayıcı)

- CNN ile uzman (val + test, 1426 diz): r_CNN − r_uzman = +0.016 [-0.009, +0.042].

| Küme | Yöntem | Diz | r |
|---|---|---|---|
| val + test | CNN | 1426 | 0.050 |
| val + test | Geleneksel (Alg. 3) | 1012 | -0.025 |
| val + test | Uzman | 1426 | 0.035 |
| train | CNN | 3442 | 0.046 |
| train | Geleneksel (Alg. 3) | 2424 | -0.033 |
| train | Uzman | 3442 | 0.060 |

### Kişi içi karşılaştırma (iki dizi de kümede olan hastalar; sağ − sol farkları)

| Küme | Yöntem | Hasta | r |
|---|---|---|---|
| val + test | CNN | 601 | 0.072 |
| val + test | Geleneksel (Alg. 3) | 334 | 0.015 |
| val + test | Uzman | 601 | 0.022 |
| train | CNN | 1446 | 0.009 |
| train | Geleneksel (Alg. 3) | 791 | -0.007 |
| train | Uzman | 1446 | 0.030 |

### İlerleyen ve ilerlemeyen dizlerde ortalama ΔAğrı (val + test; her yöntemin kendi Δ ≤ −0,7 mm tanımı)

| Yöntem | İlerleyen diz | Ort. ΔAğrı | İlerlemeyen diz | Ort. ΔAğrı |
|---|---|---|---|---|
| CNN | 302 | +0.23 | 1124 | -0.12 |
| Geleneksel (Alg. 3) | 280 | -0.32 | 732 | +0.03 |
| Uzman | 341 | +0.23 | 1085 | -0.14 |

## Sınırlılıklar

- Röntgen ile ağrı arasındaki ilişki literatürde zayıf; ağrıyı eklem aralığı dışındaki pek çok etken belirler.
- WOMAC ağrısı tek bir ziyaretteki öz bildirime dayanır; günden güne değişebilir.
- Değişim yalnızca medial en dar noktada; lateral daralma ve diğer bulgular (osteofit, kemik iliği lezyonu) yok.
- Val ve test dizleri daha önce takip ve güvensizlik deneylerinde kullanıldı; burada yeni bir soru soruldu.

