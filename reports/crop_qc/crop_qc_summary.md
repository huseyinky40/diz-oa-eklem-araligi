# Diz kırpma kalite kontrolü

_`scripts/10_apply_crop_review.py` ile gerçek dosyalardan üretildi._

## Yöntem

- `scripts/08_crop_knees.py`: Her bilateral röntgenin sol yarısı hastanın sağ dizi, sağ yarısı sol dizi kabul edildi.
  Eklem çizgisi, femur kondilinin alt kenarı (parlak→karanlık) ile hemen 2–6 mm altındaki tibia platosunun üst kenarının
  (karanlık→parlak) oluşturduğu yatay kenar çiftiyle bulundu. Eğitim veya etiket kullanılmadı.
- Görüntü kenarında bulunup üstü veya altı dokusuz olan adaylar ışınlama sınırı artefaktı sayıldı ve arama tekrarlandı.
- Kırpma: eklem merkezinde 140 × 140 mm, 1000 × 1000 piksel (0,14 mm/piksel), 16 bit PNG.

## Otomatik işaretler

| İşaret | Diz |
|---|---|
| (işaret yok) | 9390 |
| low_joint_score | 96 |
| crop_outside_image | 70 |
| knees_at_different_heights | 42 |
| possible_border_artefact | 6 |

## Görsel kontrol

| Grup | İncelenen | Doğru | Hatalı |
|---|---|---|---|
| Önceki sürüme göre konumu değişen dizler | 25 | 25 | 0 |
| Otomatik işaretli dizlerin tamamı | 198 | 165 | 33 |
| İşaretsiz dizlerden rastgele örneklem | 192 | 192 | 0 |

- İşaretsiz dizlerde hata oranı: rastgele örneklemde 0/192. Gerçek hata oranı %95 güvenle en fazla %1.9 (Clopper–Pearson üst sınırı).
- Hatalı bulunan kırpıntı: **33** diz; bunların 27 tanesinin KL notu var (bölümlere göre: {'train': 16, 'val': 8, 'test': 3}). Bu dizler `crop_usable = False` ile işaretlendi ve deneylerden çıkarılacak.
- Hata türleri: ışınlama sınırı veya görüntünün dışına taşan bölge, metal plak/vida, dizin kırpıntının dışına kayması.
- Kontrol, 320 piksellik küçük önizlemeler üzerinde görsel olarak yapıldı. Kararlar `reports/crop_qc/*/review.csv` dosyalarında.

## Kullanılabilir kırpıntılar

- Toplam diz: 9588; kullanılabilir: **9555**
- KL notu olan ve kırpıntısı kullanılabilir diz: **8926** (eğitim 6251, doğrulama 1336, test 1339)
