# Takip deneyi — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Parça 1'in CNN'i ve makale tarifiyle yazdığımız geleneksel yöntem, Parça 2 kohortunun V00 ve V06 röntgenlerinden eklem boşluğu değişimini ölçecek. Bu ölçümler, ön kayıttaki ölçütlerle uzman değişimine karşı değerlendirilecek.

**Architecture:**
- Ziyarete bağlı dosya yolları tek bir modülde (`kneeoa/visits.py`) toplanır. Mevcut V00 betikleri (03, 05, 08, 09, 10) `--visit` seçeneği kazanır; V00 için davranışları ve yolları değişmez.
- Saf analiz fonksiyonları `kneeoa/takip.py` dosyasındadır.
- `scripts/20` V06 görüntü tablosunu, `scripts/21` iki ziyaretin ölçümlerini, `scripts/22` değerlendirme raporunu üretir.

**Tech Stack:** Python 3.13 (`.venv`), PyTorch (MPS), OpenCV, pydicom, pandas, scikit-learn, matplotlib, pytest.

**Spec:** `docs/design/2026-11-01-takip-deneyi-tasarim.md` (ön kayıt). Uygulayıcı bu belgeyi de okumalıdır.

## Global Constraints

- **Hiçbir ayar, eşik, yapılandırma ya da dışlama kararı 4. yıl uzman ölçümlerine bakılarak verilmez.** Kırpma ve taraf düzeltmeleri yalnızca etiketsiz görsel kontrole dayanabilir.
- **CNN yeniden eğitilmez.**
  - Her diz iki ziyarette aynı modelle ölçülür: train dizleri kendi kat modeliyle (`fold0..4`), val ve test dizleri `full` ile.
  - V00 tahminleri `data/processed/part1_cnn_preds.csv` dosyasından alınır.
- **Değişim OAI ham ölçeğinde karşılaştırılır:** `ham = kırpıntı ölçeği × impixsz / piksel aralığı`, her ziyaret kendi değerleriyle. `impixsz` ya da piksel aralığı eksik olan diz çıkarılır.
- **Geleneksel yöntem:**
  - Yapılandırma: 100 mm / 224 piksel. Şablon ve `gap_benchmark` train KL 0 V00 dizlerinden; ilk 50 şablon dizi.
  - Birincil kural `farther_tibia=True`, ikincil kural v2 (`False`).
- **Birincil sonuç:**
  - Ana küme: val + test.
  - Hesap: MAE_Δ(CNN) − MAE_Δ(geleneksel, `farther_tibia=True`), her iki yöntemin her iki ziyarette ölçtüğü dizlerde.
  - Hasta düzeyinde eşleştirilmiş bootstrap, 2.000 tekrar, tohum 2026.
  - Yorum, tasarım §9'daki üç cümleden biri, kelimesi kelimesine.
- **İlerleme tanımı:** `event` = uzmanın Δ ≤ −0,7 mm (`part2_cohort.csv`).
- **Dosyalar:**
  - V00 çıktıları ve raporları **ezilmez**.
  - V06 çıktıları ayrı yollara yazılır: `knee_crops_v06*`, `crop_qc_v06`, `side_qc_v06`, `takip_*`.
- **Proje bir git deposu değil.** Her görev `.venv/bin/python -m pytest -q` geçişi ve `docs/research_log.md` kaydıyla biter. Kullanıcıya dönük her metin Türkçe olur.

## Review Focus

1. **V06'da görüntü yerleşimi ters olan bir cihaz:** iç ve dış taraf sessizce yer değiştirir. Bunu Task 2'deki üretici/modalite bazlı taraf kontrolü ve Task 4'teki etiketsiz tutarlılık kapısı yakalar: üreticiye göre medyan |Δ_CNN| > 1 mm ise durulur.
2. **Swissray V00 ölçek oranı (1,116):** Her ziyaret kendi oranıyla çevrilmezse sahte bir değişim çıkar. → Task 3, `test_to_raw_uses_each_visits_ratio`.
3. **Bir train dizinin V06'da başka bir modelle ölçülmesi** (örneğin `full` ile): sızıntı ve iyimserlik yaratır. → Task 3, `test_model_sources_follow_v00`.
4. **Tek ziyarette ölçülebilen dizlerin kafa kafaya karşılaştırmaya karışması.** → Task 3, `test_head_to_head_uses_complete_rows_only`.
5. **Yeni cihazlarda (GE, Siemens, FUJIFILM Corporation, DX) kırpma hatası:** Bunlar genel rastgele örneklemde az temsil edilir. → Task 1–2: V06 rastgele örneklemi üretici başına 32 kırpıntı.

---

### Task 1: Ziyaret yolları, V06 görüntü tablosu ve V06 kırpıntıları

**Files:**
- Create: `kneeoa/visits.py`, `tests/test_visits.py`, `scripts/20_build_images_v06.py`
- Modify:
  - `scripts/03_verify_archives.py`: kendi `VISITS` sözlüğü yerine `visit_paths` kullanacak.
  - `scripts/05_side_marker_qc.py`: 4. konumsal argüman `visit`, varsayılan V00.
  - `scripts/08_crop_knees.py`, `scripts/09_crop_qc_sheets.py`, `scripts/10_apply_crop_review.py`: `--visit`, varsayılan V00.

**Interfaces:**
- Produces: `visit_paths(visit: str) -> dict`. Mutlak yollar döner; anahtarlar `images, crops, thumbs, crop_table, crop_qc, side_qc, verification, dicom, manifest`. Bilinmeyen ziyaret için `KeyError`.
- Produces: `data/processed/images_v06.csv` (images_v00 ile aynı temel sütunlar: `src_subject_id, accession_number, visit, manufacturer, modality, pixel_spacing_mm, photometric, dicom_file`, ek olarak `split`).
- Produces: `data/processed/knee_crops_v06/`, `knee_crops_v06_thumbs/`, `knee_crops_v06.csv`. Sütunlar V00'daki gibi; `crop_file` değeri `data/processed/knee_crops_v06/<knee_id>.png`.

- [ ] **Step 1: Başarısız testi yaz** (`tests/test_visits.py`)

```python
def test_v00_paths_are_the_historical_ones():
    p = visit_paths("V00")
    assert p["crop_table"].endswith("data/processed/knee_crops_v00.csv")
    assert p["crops"].endswith("data/processed/knee_crops_v00")
    assert p["crop_qc"].endswith("reports/crop_qc") and p["side_qc"].endswith("reports/side_qc")
    assert p["verification"].endswith("data/manifests/xray_archive_verification.csv")

def test_v06_never_writes_where_v00_lives():
    a, b = visit_paths("V00"), visit_paths("V06")
    assert all(a[k] != b[k] for k in a)

def test_unknown_visit_raises():
    with pytest.raises(KeyError):
        visit_paths("V03")
```

- [ ] **Step 2:** `.venv/bin/python -m pytest tests/test_visits.py -q` → FAIL (ImportError).
- [ ] **Step 3: `kneeoa/visits.py` dosyasını yaz.**
  - V00 değerleri bugünkü sabit yollar. V06: `images_v06.csv`, `knee_crops_v06`, `knee_crops_v06_thumbs`, `knee_crops_v06.csv`, `reports/crop_qc_v06`, `reports/side_qc_v06`, `xray_archive_verification_v06.csv`, `data/interim/xray_dicom_v06`, `v06_bpa_knee_manifest.csv`.
  - Betikleri bu fonksiyonu kullanacak şekilde değiştir.
  - `08` dosyasında yollar işçi süreçlere `job` demetiyle geçer; modül düzeyi `CROPS` / `THUMBS` kaldırılır.
  - `09 --visit V06` dosyasında rastgele örneklem **üretici başına 32 kırpıntı** olur. Üretici bilgisi, `images_v06.csv` ile `accession_number` üzerinden eşleştirilerek alınır. V00 davranışı değişmez.
- [ ] **Step 4:** `.venv/bin/python -m pytest -q` → hepsi PASS.
- [ ] **Step 5: `scripts/20_build_images_v06.py` dosyasını yaz ve çalıştır.**
  - Yalnızca `status == "ok"` olan arşivler alınır.
  - Beklenen: 2.826 satır, 2.826 hasta. Tekrarlanan hasta ya da eksik DICOM varsa `SystemExit`.
- [ ] **Step 6: V00 için gerilemenin olmadığını doğrula.**
  - Komut: `.venv/bin/python scripts/08_crop_knees.py --visit V00`
  - Beklenen: Bütün kırpıntılar zaten var; hiçbiri yeniden yazılmaz. `knee_crops_v00.csv` dosyasının satır sayısı ve `crop_usable` toplamı değişmez (9.588 / 9.555). Çalıştırmadan önce tablo yedeklenir ve sonra `cmp` ile karşılaştırılır.
  - Fark çıkarsa yedek geri konur ve hata ayıklanır.
- [ ] **Step 7: V06 kırpıntılarını üret.**
  - Komut: `.venv/bin/python scripts/08_crop_knees.py --visit V06 > logs/08_crop_knees_v06.log 2>&1`
  - Beklenen: 5.652 kırpıntı (2.826 görüntü × 2 diz) ve otomatik işaret özeti.
- [ ] **Step 8:** `pytest -q` yeşil; `research_log` kaydı (sayılar ve işaretler).

### Task 2: V06 taraf ve kırpma kontrolü (görsel, etiketsiz)

**Files:**
- Create (betiklerin çıktısı): `reports/side_qc_v06/`, `reports/crop_qc_v06/{random,flagged}/`, `reports/crop_qc_v06/crop_qc_summary.md`
- Modify: `data/processed/knee_crops_v06.csv` (`crop_review`, `crop_usable` sütunları eklenir)

**Interfaces:**
- Consumes: Task 1'deki `--visit V06` betikleri.
- Produces: `knee_crops_v06.csv` içinde `crop_usable` sütunu. Task 4 bunu kullanır.

- [ ] **Step 1: Taraf kontrolü.**
  - Komut: `.venv/bin/python scripts/05_side_marker_qc.py 3 2026 "" V06` (her üretici/modalite için 3 görüntü).
  - Kontak sayfalarına bakılıp `r_marker_half` doldurulur.
  - Beklenen: Her satır `left` (ya da işaret görünmüyor). **Bir cihazda `right` çıkarsa dur:** o cihazın kuralı `08` dosyasında cihaz bazında düzeltilir, karar kaydedilir ve Task 1 Step 7 o cihaz için tekrar çalıştırılır.
- [ ] **Step 2: Kırpma kontrol sayfaları.**
  - Komut: `.venv/bin/python scripts/09_crop_qc_sheets.py --visit V06`
  - Sayfalara bakılıp `crop_ok` doldurulur: 1 = eklem ortada, 0 = yanlış bölge.
  - İşaretli kırpıntıların hepsi ve üretici başına 32 rastgele kırpıntı incelenir.
- [ ] **Step 3: Kontrolü uygula.**
  - Komut: `.venv/bin/python scripts/10_apply_crop_review.py --visit V06`
  - Beklenen: Özet raporu yazılır. İşaretsiz rastgele örneklemde hata varsa, hata oranı ve türü kaydedilir. Oran %5'i aşarsa dur ve kırpma algoritmasını yalnızca görsel bulguya dayanarak gözden geçir.
- [ ] **Step 4:** `pytest -q` yeşil; `research_log` kaydı (cihaz bazında taraf sonucu, kırpma hata oranı, `crop_usable` sayısı).

### Task 3: Değişim analizinin saf fonksiyonları

**Files:**
- Create: `kneeoa/takip.py`, `tests/test_takip.py`

**Interfaces:**
- Produces:
  - `to_raw(crop_mm, impixsz, spacing) -> np.ndarray`
  - `model_sources(preds_v00: pd.DataFrame, knee_ids) -> pd.Series`: `knee_id` → `"full"` ya da `"foldK"`. Bir dizin birden fazla V00 satırı varsa ya da hiç satırı yoksa `ValueError`.
  - `change_agreement(d_ref, d_method) -> dict` (anahtarlar: `n, mae, bias, loa_low, loa_high, ccc, r`)
  - `srm(d) -> float` (ddof = 1)
  - `detection(event, d_method, threshold=-0.7) -> dict` (anahtarlar: `n, auc, sens, spec`)
  - `head_to_head(df, ref, a, b, groups) -> dict`: Yalnızca `ref`, `a`, `b` sütunlarının hepsi dolu olan satırlarda `paired_bootstrap(df[ref], df[a], df[b], df[groups], mae)` döner; ek olarak `n`.
  - `interpret_primary(lo, hi) -> str`: tasarım §9'daki üç cümle, kelimesi kelimesine.

- [ ] **Step 1: Başarısız testleri yaz** (`tests/test_takip.py`; küçük elle yazılmış diziler, sadece kod doğruluğu için)

```python
def test_to_raw_uses_each_visits_ratio():
    assert to_raw([4.0], [0.1116], [0.1]).tolist() == pytest.approx([4.464])
    assert to_raw([4.0], [0.2], [0.2]).tolist() == pytest.approx([4.0])

def test_model_sources_follow_v00():
    p = pd.DataFrame({"knee_id": ["a", "b", "c"], "source": ["fold3", "full", "full"]})
    assert model_sources(p, ["a", "b"]).to_dict() == {"a": "fold3", "b": "full"}
    with pytest.raises(ValueError):
        model_sources(p, ["z"])

def test_change_agreement_and_srm():
    m = change_agreement([0.0, -1.0, -0.5], [0.1, -0.9, -0.5])
    assert m["n"] == 3 and m["mae"] == pytest.approx(0.2 / 3) and m["bias"] == pytest.approx(0.2 / 3)
    assert srm([-1.0, -2.0, -3.0]) == pytest.approx(-2.0)

def test_detection_counts_loss_as_positive_score():
    d = detection([True, False, True, False], [-1.0, 0.1, -0.8, -0.2])
    assert d["auc"] == 1.0 and d["sens"] == 1.0 and d["spec"] == 1.0

def test_head_to_head_uses_complete_rows_only():
    df = pd.DataFrame({"ref": [0, -1, -1, np.nan], "a": [0, -1, np.nan, 0], "b": [1, 0, -1, 0], "g": [1, 2, 3, 4]})
    assert head_to_head(df, "ref", "a", "b", "g")["n"] == 2

def test_primary_wording_covers_three_cases():
    assert interpret_primary(-0.3, -0.1) == "CNN, eklem boşluğu değişimini geleneksel yöntemden daha doğru ölçüyor."
    assert interpret_primary(-0.1, 0.1) == "Bu veride CNN'in değişim ölçümündeki üstünlüğü gösterilemedi."
    assert interpret_primary(0.1, 0.3).endswith("geleneksel yöntem değişimi anlamlı ölçüde daha doğru ölçüyor.")
```

- [ ] **Step 2:** `.venv/bin/python -m pytest tests/test_takip.py -q` → FAIL (ImportError).
- [ ] **Step 3: `kneeoa/takip.py` dosyasını yaz.**
  - Mümkün olan yerde `kneeoa.metrics` kullanılır: `mae`, `lins_ccc`, `pearson_r`, `bland_altman`, `auc`, `paired_bootstrap`.
  - NaN içeren çiftler hesap dışı bırakılır.
- [ ] **Step 4:** `pytest -q` → hepsi PASS. `research_log` kaydı gerekmez; Task 4'ün kaydında anılır.

### Task 4: İki ziyaretin ölçümü

**Files:**
- Modify:
  - `kneeoa/jsw_model.py`: `load_trained(name: str) -> JSWRegressor` eklenir. `data/models/jsw_cnn/{name}.pt` dosyasındaki `state_dict` yüklenir; model `eval` modunda ve `get_device()` üzerinde döner.
  - `kneeoa/traditional/pipeline.py`: `reference_from_train(labels: pd.DataFrame, n_template: int = 50) -> tuple[float, np.ndarray]` eklenir.
    - `labels`, `jsw_labels_v00.csv` tablosunun `mask_mcmjsw == 1` satırlarıdır ve `xrkl` sütunuyla birleştirilmiştir.
    - train ve `xrkl == 0` olan satırlar `knee_id` sırasına göre alınır.
    - `gap_mm` = `mcmjsw` medyanı; şablon = ilk 50 dizden `make_template`.
- Create: `scripts/21_takip_measure.py`
- Test: `tests/test_jsw_model.py`, `tests/test_traditional_pipeline.py`

**Interfaces:**
- Consumes:
  - Task 1: `visit_paths`.
  - Task 2: `knee_crops_v06.csv` içindeki `crop_usable`.
  - Task 3: `model_sources`.
- Produces: `data/processed/takip_measurements.csv`, kohort dizi başına bir satır. Sütunlar:
  - Kimlik ve gruplar: `knee_id, src_subject_id, split, source`.
  - Ölçek: `impixsz0, spacing0, impixsz6, spacing6`.
  - Cihaz: `manufacturer0, manufacturer6, modality6`.
  - Kullanılabilirlik: `usable0, usable6`.
  - CNN (kırpıntı ölçeği): V00 için `cnn0_<hedef>`, V06 için `cnn6_<hedef>` (17 hedef). Ayrıca `cnn0_lat_min`, `cnn6_lat_min`.
  - Geleneksel: `trad{0,6}_{med,lat}_{alg3,v2}`.
  - Uzman ve alt grup: `mjsw0, mjsw48, delta_mm, event, xrkl, incstps0`.

- [ ] **Step 1: Başarısız testleri yaz** (gerçek dosya yoksa atlanır)

```python
@pytest.mark.skipif(not os.path.exists("data/models/jsw_cnn/full.pt"), reason="needs trained models")
def test_load_trained_restores_target_scaling():
    m = load_trained("full")
    assert not m.training and float(m.t_std[0]) > 0.1      # buffers come from the checkpoint, not defaults

@pytest.mark.skipif(not os.path.exists(LABELS), reason="needs processed labels")
def test_reference_matches_part1():
    gap, tpl = reference_from_train(labels_with_kl())
    assert gap == pytest.approx(4.614, abs=1e-3) and tpl.dtype == np.uint8   # logs/13_traditional_jsw_v2.log
```

- [ ] **Step 2:** testler FAIL (ImportError).
- [ ] **Step 3:** İki fonksiyonu yaz.
- [ ] **Step 4:** `pytest -q` → PASS.
- [ ] **Step 5: `scripts/21_takip_measure.py` dosyasını yaz.**
  - **CNN V06:** her `source` grubu kendi modeliyle `predict` edilir. Girdi olarak V06'da `crop_usable` olan dizler kullanılır.
  - **Geleneksel:** iki ziyaret × iki kural; `measure_jsw_traditional(..., out_px=224, fov_mm=100, farther_tibia=...)`.
  - **Ölçek bilgisi:**
    - `impixsz`, proje 16 ham tablosundan, `(src_subject_id, side, visit)` ile alınır.
    - Piksel aralığı, ilgili ziyaretin kırpma tablosundaki `native_spacing_mm` değeridir.
  - **Kapı (etiketsiz, yazdırılır):** V06 üreticisine göre medyan |cnn6_mcmjsw − cnn0_mcmjsw| (kırpıntı ölçeği). Bir üreticide > 1 mm ise betik `SystemExit` ile durur. Bu değer uzman etiketi kullanmaz.
  - **Tutarlılık kontrolü:** `split == "train"` olan her dizin `source` değeri `fold` ile başlamalı; val/test dizlerinde `"full"` olmalı. Değilse `SystemExit`.
- [ ] **Step 6: Betiği çalıştır.**
  - Komut: `.venv/bin/python scripts/21_takip_measure.py > logs/21_takip_measure.log 2>&1` (arka planda)
  - Beklenen: 4.881 satır. Kapı geçilir. Kapsam yazdırılır.
- [ ] **Step 7:** `pytest -q` yeşil; `research_log` kaydı (kapsam, kapı sonuçları; **henüz uzman karşılaştırması yok**).

### Task 5: Değerlendirme ve rapor

**Files:**
- Create: `scripts/22_takip_evaluate.py`, `reports/takip_change.md`, `reports/figures/takip_{scatter,bland_altman,roc}.png`
- Modify: `README.md` (betik 19–22 ve V06 komutları), `docs/research_log.md`

**Interfaces:**
- Consumes: Task 3'ün fonksiyonları ve Task 4'ün `takip_measurements.csv` dosyası.

- [ ] **Step 1: `scripts/22_takip_evaluate.py` dosyasını yaz.** Akış:
  1. Her yöntem ve her ziyaret için `to_raw`.
  2. Δ_yöntem = ham6 − ham0. Referans: `delta_mm`.
  3. **Kümeler:** ana (val + test) ve destekleyici (train).
  4. **Her küme ve her yöntem için:** kapsam, `change_agreement`, `srm` (yöntem ve uzman), `detection`, V06 tek seferlik MAE/CCC. V06 doğruluğu üretici grubuna göre ayrılır; "görülmüş" üretici listesi `images_v00.csv` dosyasından hesaplanır.
  5. **Birincil:** ana kümede `head_to_head(df, "delta_mm", "d_cnn", "d_trad_alg3", "src_subject_id")` → `interpret_primary`.
  6. **İkincil:** v2 kuralı; AUC farkı (`paired_bootstrap` ile `auc`); alt gruplar (KL 0–1 / ≥ 2, `incstps`, görülmemiş üretici); lateral (tanımlayıcı).
  7. **Rapor:** Türkçe. Ön kayıt bağlantısı, birincil sonuç ve tasarım §10'daki sınırlılıklar bölümü olur.
- [ ] **Step 2: Betiği çalıştır.**
  - Komut: `.venv/bin/python scripts/22_takip_evaluate.py > logs/22_takip_evaluate.log 2>&1`
  - Beklenen: Rapor ve 3 şekil yazılır. Günlük, karar cümlesiyle biter.
- [ ] **Step 3:** `pytest -q` yeşil; README ve `research_log` kaydı (sonuç tablosu ve yorum).
