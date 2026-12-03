# Diz kırpma kalite kontrolü — 4. yıl (V06)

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
| (işaret yok) | 5525 |
| low_joint_score | 57 |
| crop_outside_image | 45 |
| knees_at_different_heights | 28 |

## Görsel kontrol

| Grup | İncelenen | Doğru | Hatalı |
|---|---|---|---|
| Otomatik işaretli dizlerin tamamı | 127 | 114 | 13 |
| İşaretsiz dizlerden rastgele örneklem | 224 | 221 | 3 |

- İşaretsiz dizlerde hata oranı: rastgele örneklemde 3/224. 
- Hatalı bulunan kırpıntı: **16** diz; bunların 15 tanesinin KL notu var (bölümlere göre: {'train': 12, 'val': 2, 'test': 1}). Bu dizler `crop_usable = False` ile işaretlendi ve deneylerden çıkarılacak.
- Hata türleri: ışınlama sınırı veya görüntünün dışına taşan bölge, metal plak/vida, dizin kırpıntının dışına kayması.
- Kontrol, 320 piksellik küçük önizlemeler üzerinde görsel olarak yapıldı. Kararlar `reports/crop_qc_v06/*/review.csv` dosyalarında.

## Kullanılabilir kırpıntılar

- Toplam diz: 5652; kullanılabilir: **5636**
- KL notu olan ve kırpıntısı kullanılabilir diz: **5598** (eğitim 3961, doğrulama 819, test 818)
