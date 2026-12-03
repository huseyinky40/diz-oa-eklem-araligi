# Değişim için "emin değilim" skoru

_`scripts/29_degisim_guvenilirlik.py` ile üretildi. Ön kayıt: `docs/design/2026-11-02-ek-analizler-tasarim.md` (A; sonuçlar hesaplanmadan yazıldı). 6 modelin val/test takip dizlerindeki ölçümleri kullanıldı; yeniden eğitim yok._

## Tanımlar

- **u_Δ:** 6 modelin (tam model ve kat 0–4) aynı dizde ölçtüğü 4 yıllık değişimin (ham ölçek) standart sapması.
- **Eşik τ = 0.334 mm:** val'deki 711 dizin u_Δ'sının %95'lik dilimi.
- **e_Δ:** |tam modelin değişimi − uzmanın değişimi|.
- Tekrar üretilebilirlik: tam modelin değişimi ile takip deneyindeki değişim arasındaki en büyük fark 0.00e+00 mm.

## Birincil sonuç (test)

- İşaretli dizler: 35 (%4.9); MAE_Δ **0.512 mm**.
- İşaretsiz dizler: 682; MAE_Δ **0.195 mm**.
- Fark **+0.317 mm**, %95 GA [+0.200, +0.453] (hasta düzeyinde bootstrap, 2000 tekrar).
- **Yorum: Değişim güvensizlik skoru, CNN'in hatalı değişim ölçümlerini ayırt ediyor.**

## İkincil sonuçlar (tanımlayıcı, test)

- Spearman(u_Δ, e_Δ) = 0.345.
- u_Δ'nın büyük değişim hatasını (e_Δ > 0.5 mm, 68 diz) ayırt etme AUC'si: 0.755.
- u_Δ ile tek ziyaret skorlarının büyüğü arasındaki Spearman: 0.588 (1'e yakınsa u_Δ yeni bilgi taşımıyor).

### Risk–kapsam

| Uzmana bırakılan en güvensiz dizler | Kalan diz | Kalan dizlerde MAE_Δ (mm) |
|---|---|---|
| %0 | 717 | 0.210 |
| %1 | 710 | 0.207 |
| %2 | 703 | 0.204 |
| %5 | 681 | 0.194 |
| %10 | 645 | 0.182 |
| %20 | 574 | 0.168 |

### Büyük hataların yakalanması

| Uzmana bırakılan | Diz | e_Δ > 0.5 mm yakalanan (/68) | Rastgele | e_Δ > 1.0 mm yakalanan (/9) | Rastgele |
|---|---|---|---|---|---|
| τ ile işaretlenen | 35 | 17 | 3.3 | 4 | 0.4 |
| en güvensiz %5 | 36 | 18 | 3.4 | 4 | 0.5 |
| en güvensiz %10 | 72 | 27 | 6.8 | 6 | 0.9 |
| en güvensiz %20 | 143 | 38 | 13.6 | 8 | 1.8 |

## Sınırlılıklar

- 6 model aynı mimaride ve aynı veriyle eğitildi; hepsinin birlikte yanıldığı değişimlerde u_Δ küçük kalır.
- Uzmanın değişim ölçümünün de okuma hatası var; e_Δ'nın bir kısmı uzmandan gelir.
- Val ve test dizleri daha önce takip ve güvensizlik deneylerinde kullanıldı; eşik yalnızca val'den.

