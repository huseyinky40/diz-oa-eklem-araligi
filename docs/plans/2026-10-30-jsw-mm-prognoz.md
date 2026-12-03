# Milimetrik JSW ölçümü ve 4 yıllık daralma tahmini — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Röntgen kırpıntılarından medial/lateral eklem boşluğunu (JSW) mm olarak ölçen bir CNN kurmak. Bu CNN'i ve makalenin geleneksel yöntemini OAI uzman ölçümlerine karşı aynı test dizlerinde karşılaştırmak. Ardından röntgenin 4 yıllık medial JSW kaybı tahminine, uzman ölçümleri ve klinik bilgilerin ötesinde katkısını dört modelle (A, A+G, B, B+G) ölçmek.

**Architecture:**
- `kneeoa/` adlı küçük bir Python paketi saf ve test edilebilir fonksiyonları tutar: metrikler, bölmeler, etiketler, geleneksel yöntem, CNN, prognoz.
- `scripts/12–17` bu fonksiyonları gerçek veride sırayla çalıştırır ve çıktılarını `data/processed/`, `data/models/` ve `reports/` altına yazar.
- Test kümesi yalnızca değerlendirme betiklerinde (15 ve 17) ve bir kez okunur.

**Tech Stack:**
- Python 3.13 (`.venv`)
- PyTorch + torchvision (MPS)
- scikit-learn, scipy, OpenCV, pandas
- matplotlib, pytest

**Spec:** `docs/design/2026-10-30-jsw-mm-ve-prognoz-tasarim.md` (onaylı). Uygulayıcı bu belgeyi de okumalıdır.

## Global Constraints

- Bölmeler yalnızca `data/processed/splits_v00.csv`'den gelir (hasta düzeyi; train 3.355 / val 720 / test 719 hasta). Bölmeler yeniden üretilmez.
- Test kümesi en sonda **bir kez** kullanılır. Model, eşik, çözünürlük ve özellik seçimi yalnızca train ve val ile yapılır.
- Parça 2 girdileri yalnızca baseline (V00) bilgisidir. Takip ziyaretlerinden gelen hiçbir değer girdi olamaz.
- Doldurma, ölçekleme ve PCA yalnızca train üzerinde öğrenilir ve diğer kümelere uygulanır.
- Yalnızca `crop_usable == True` kırpıntılar kullanılır.
- Rastgelelik tohumu her yerde `2026`.
- **Sentetik veri eğitimde veya değerlendirmede kullanılmaz.** Birim testlerindeki küçük elle çizilmiş diziler yalnızca kodun doğruluğunu sınamak içindir ve hiçbir sonuca girmez.
- Tüm veri, model ağırlıkları ve tahminler `data/` altında kalır. `data/` paylaşılmaz (NDA).
- OAI JSW etiketleri: `oai_kxrquantjsw01`, `readprj == "16"`, `visit == "V00"` (48. ay için `"V06"`).
- Parça 1 hedefleri (17 değer):
  - `mcmjsw`
  - `jsw150, jsw175, jsw200, jsw225, jsw250, jsw275, jsw300`
  - `ljsw700, ljsw725, ljsw750, ljsw775, ljsw800, ljsw825, ljsw850, ljsw875, ljsw900`
- CNN eğitiminde yatay aynalama **artırma olarak kullanılmaz**. Medial ve lateral taraf yer değiştirir. Aynalama yalnızca sol dizleri hizalamak için yapılır (`medial_side_in_crop`).
- Parça 2'nin dört modeli (A, A+G, B, B+G) önceden belirlenmiştir. Hepsi aynı kurallarla eğitilir ve sonuçtan bağımsız olarak raporlanır.
- Bu proje git deposu değildir. Her görevin son adımı `pytest -q` geçişi ve `docs/research_log.md` güncellemesidir.

## Review Focus

Uygulamada en çok ısırabilecek, testlerin özellikle yakalaması gereken beş durum:

1. **Sol dizin aynalanması:** Aynalamadan sonra medial taraf her iki dizde de kırpıntının sağında olmalı. Yanlış yönde aynalama medial/lateral etiketleri ters eşleştirir; sonuç hata vermeden yanlış çıkar. → Task 3, `test_oriented_crop_puts_medial_right`.
2. **Kemik kemiğe (`mjswbb == 1`, mJSW = 0) ve ölçülemeyen (`nommjsw == 1`) dizler:** Birincisi geçerli 0 değeri olarak kalmalı, ikincisi maskelenmeli. → Task 3, `test_labels_keep_bone_on_bone_and_mask_unmeasurable`.
3. **Çapraz üretimde hasta sızıntısı:** Bir hastanın iki dizi farklı katlarda olmamalı. → Task 2, `test_subject_folds_keep_knees_together`.
4. **Takip verisinin girdiye karışması:** Parça 2 özellik setlerinde V06'dan gelen veya hedefle türetilmiş bir sütun olmamalı. → Task 8, `test_feature_sets_exclude_followup_and_target`.
5. **Ölçek uyumsuzluğu:** OAI `impixsz` ile DICOM piksel aralığı farklıysa mm karşılaştırması sistematik hatalı olur. → Task 3, `scale_check` raporu, `test_scale_ratio_is_computed` ve `test_targets_scaled_by_factor`.

---

### Task 1: Paket iskeleti, bağımlılıklar ve metrikler

**Files:**
- Create: `kneeoa/__init__.py`, `kneeoa/metrics.py`, `tests/test_metrics.py`, `pytest.ini`
- Modify: `requirements.txt` (ekle: `scipy==1.14.1`, `scikit-learn==1.5.2`, `torch==2.5.1`, `torchvision==0.20.1`, `matplotlib==3.9.2`, `pytest==8.3.3`)

**Interfaces:**
- Produces:
  - `mae(y, p) -> float`, `rmse(y, p) -> float`, `pearson_r(y, p) -> float`
  - `lins_ccc(y, p) -> float`
  - `bland_altman(y, p) -> dict(bias, loa_low, loa_high)`
  - `paired_bootstrap(y, p_a, p_b, groups, stat, n_boot=2000, seed=2026) -> dict(diff, lo, hi)`

    `stat(y, p) -> float` her iki tahmine uygulanır ve `diff = stat(y,p_a) - stat(y,p_b)` döner. Yeniden örnekleme `groups` (hasta kimliği) düzeyinde yapılır.
  - `auc(y_bin, score) -> float`, `brier(y_bin, prob) -> float`

  Tüm fonksiyonlar `NaN` içeren çiftleri hesap dışı bırakır.

- [ ] **Step 1: Bağımlılıkları kur.** `.venv/bin/pip install -r requirements.txt`. Ardından `.venv/bin/python -c "import torch; print(torch.backends.mps.is_available())"` çalıştır; beklenen `True`.
- [ ] **Step 2: Başarısız testleri yaz** (`tests/test_metrics.py`):

```python
def test_mae_rmse():
    assert mae([1, 2, 3], [1, 2, 5]) == pytest.approx(2 / 3)
    assert rmse([0, 0], [3, 4]) == pytest.approx(np.sqrt(12.5))

def test_ccc_perfect_and_shifted():
    y = np.array([1.0, 2, 3, 4])
    assert lins_ccc(y, y) == pytest.approx(1.0)
    assert lins_ccc(y, y + 1) < 1.0

def test_bland_altman_bias():
    r = bland_altman([1, 2, 3], [2, 3, 4])
    assert r["bias"] == pytest.approx(1.0) and r["loa_low"] == pytest.approx(1.0)

def test_paired_bootstrap_resamples_groups_and_is_deterministic():
    y = np.arange(20.0); a = y + 0.1; b = y + 1.0; g = np.repeat(np.arange(10), 2)
    r1 = paired_bootstrap(y, a, b, g, mae, n_boot=200)
    r2 = paired_bootstrap(y, a, b, g, mae, n_boot=200)
    assert r1 == r2 and r1["diff"] == pytest.approx(-0.9) and r1["hi"] < 0

def test_metrics_ignore_nan_pairs():
    assert mae([1, np.nan, 3], [1, 5, 3]) == 0.0
```

- [ ] **Step 3:** `.venv/bin/python -m pytest -q tests/test_metrics.py` → FAIL (modül yok).
- [ ] **Step 4:** `kneeoa/metrics.py` dosyasını yaz. CCC: `2·cov / (var_y + var_p + (mean_y − mean_p)²)`. `pytest.ini`: `testpaths = tests`, `pythonpath = .`
- [ ] **Step 5:** `pytest -q` → PASS.

### Task 2: Hasta düzeyinde çapraz üretim katları

**Files:**
- Create: `kneeoa/splits.py`, `tests/test_splits.py`

**Interfaces:**
- Produces:
  - `load_splits(path="data/processed/splits_v00.csv") -> pd.DataFrame[src_subject_id, split]`
  - `subject_folds(subject_ids: Iterable[int], k=5, seed=2026) -> dict[int, int]`

    Her hastaya 0..k−1 arası bir kat atar; deterministiktir; kat büyüklükleri en fazla 1 farklıdır.

- [ ] **Step 1: Testleri yaz:**
  - `test_subject_folds_deterministic_and_balanced`: aynı girdiye aynı çıktı; kat boyutları `max − min ≤ 1`.
  - `test_subject_folds_keep_knees_together`: knee tablosuna eşlenince aynı `src_subject_id`'nin tüm satırları tek katta.
- [ ] **Step 2:** FAIL doğrula.
- [ ] **Step 3:** Uygula. Hastaları sırala, `np.random.default_rng(seed).permutation` uygula, ardından `i % k` ile kat ata.
- [ ] **Step 4:** PASS.

### Task 3: Parça 1 etiketleri, kırpıntı yönü ve ölçek kontrolü

**Files:**
- Create: `kneeoa/crops.py`, `kneeoa/jsw_labels.py`, `scripts/12_build_jsw_labels.py`, `tests/test_jsw_labels.py`
- Outputs: `data/processed/jsw_labels_v00.csv`, `reports/part1_scale_check.md`

**Interfaces:**
- Produces:
  - `TARGETS: list[str]`: Global Constraints'teki 17 değer, aynı sırayla.
  - `oriented_crop(crop_file: str, knee: str) -> np.ndarray[float32]`

    16 bit kırpıntıyı okur. `knee == "L"` ise yatay aynalar, böylece medial taraf daima sağda olur. Kırpıntı tablosundaki `medial_side_in_crop` R için `"right"`, L için `"left"`.
  - `build_jsw_labels(jsw_txt, crops_csv, splits) -> pd.DataFrame`

    Sütunlar:
    - `knee_id, src_subject_id, side, knee, split, crop_file`
    - 17 hedef
    - 17 `mask_<hedef>` (1 = kayba girer)
    - `mjswbb, nommjsw, nomjswx, noljswx, incplm, incpll`
    - `impixsz, native_spacing_mm`

    Kurallar:
    - V00 ve proje 16; yalnızca `crop_usable`.
    - `mask_mcmjsw = 0` eğer `nommjsw == 1` veya değer NaN.
    - Medial profil maskesi `nomjswx == 1` ise 0; lateral profil maskesi `noljswx == 1` ise 0. NaN olan her hedefin maskesi 0.
    - `mjswbb == 1` olan dizlerde `mcmjsw = 0` geçerli değerdir ve maskesi 1 kalır.
  - `scale_check(labels) -> dict(median_ratio, p05, p95, n)`: `impixsz / native_spacing_mm` oranının dağılımı.
  - Ölçek uyumu (tek kural, her yerde aynı):
    - Tabloda `scale_factor = native_spacing_mm / impixsz` tutulur.
    - 17 hedef sütunu **kırpıntı ölçeğindeki mm**'dir: `ham OAI değeri × scale_factor`. Ham değerler `raw_<hedef>` sütunlarında saklanır.
    - CNN, geleneksel yöntem ve Parça 1 değerlendirmesi yalnızca kırpıntı ölçeğindeki sütunları kullanır.
    - Parça 2'nin hedefi ve B özellikleri ham OAI değerleriyle kalır; ikisi de aynı kaynaktan geldiği için kendi aralarında tutarlıdır.

- [ ] **Step 1: Testleri yaz.** Fikstür: gerçek tablodan alınmış birkaç satırın kopyasını taklit eden elle yazılmış küçük bir `DataFrame`.
  - `test_oriented_crop_puts_medial_right`: Sol sütunu 1, sağ sütunu 0 olan 3×3'lük bir diziyi PNG olarak `tmp_path`'e yaz. `oriented_crop(path, "L")` sonucunda sağ sütun 1 olmalı; `"R"` ise değişmemeli.
  - `test_labels_keep_bone_on_bone_and_mask_unmeasurable`
  - `test_labels_only_v00_proj16_usable`
  - `test_scale_ratio_is_computed`
  - `test_targets_scaled_by_factor`: `impixsz = 0.15`, `native_spacing_mm = 0.165` olan bir satırda `mcmjsw == raw_mcmjsw * 1.1`.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Uygula. `scripts/12_build_jsw_labels.py` çıktıları yazar.
  - Medyan oran 0,98–1,02 dışındaysa raporun başına **UYARI** yaz.
  - JSW profilindeki x konumlarının (0,150 … 0,900) ve `cfwdth`'nin tanımını NDA veri sözlüğündeki açıklamalardan rapora aktar. Tam tanım bulunamazsa bunu açıkça yaz. Plandaki karşılaştırmalar yalnızca minimumlar ve doğrudan OAI hedefleri üzerinden yapıldığı için bu belirsizlik sonuçları etkilemez.
- [ ] **Step 4:** PASS. Betiği çalıştır. Beklenen yaklaşık sayılar (tasarım Bölüm 6): `mcmjsw` maskesi 1 olan ≈ 6.164 diz; tam lateral profil ≈ 5.362.
- [ ] **Step 5:** `docs/research_log.md`'ye ölçek kontrolü sonucunu ekle (etiket: **Yöntem**).

### Task 4: DexiNed (makalenin kenar modeli)

**Files:**
- Create: `kneeoa/traditional/__init__.py`, `kneeoa/traditional/dexined_model.py` (resmî depodan alınan model tanımı, lisans başlığıyla), `kneeoa/traditional/dexined.py`, `tests/test_dexined.py`
- Outputs: `data/models/dexined/` (ağırlıklar), `docs/research_log.md` (kaynak ve lisans kaydı)

**Interfaces:**
- Produces:
  - `load_dexined(weights_path: str, device: str) -> torch.nn.Module` (eval modunda)
  - `dexined_edges(model, img_u8: np.ndarray[H,W]) -> np.ndarray[H,W] uint8`

    Makaledeki gibi koyu kenar / beyaz arka plan döndürür: `255 − sigmoid(fused) * 255`. Girdi 3 kanala çoğaltılır ve resmî ön işleme uygulanır.

- [ ] **Step 1:** Resmî DexiNed deposunun (xavysp/DexiNed) PyTorch model tanımını ve BIPED kontrol noktasını bul. Lisansı doğrula ve depo commit/sürümüyle birlikte `docs/research_log.md`'ye yaz. Lisans izin vermiyorsa **dur ve kullanıcıya sor.**
- [ ] **Step 2:** `test_dexined_shape_and_range` yaz. Gerçek bir kırpıntının `crop_usable` örneğinde çıktı girdiyle aynı boyutta olmalı, dtype uint8 olmalı ve 0'dan farklı ile 255'ten farklı pikseller içermeli. Ağırlık dosyası yoksa `pytest.skip` ile atla.
- [ ] **Step 3:** FAIL → uygula → PASS.

### Task 5: Makalenin geleneksel JSW hattı

**Files:**
- Create: `kneeoa/traditional/edges.py`, `kneeoa/traditional/pipeline.py`, `scripts/13_traditional_jsw.py`, `tests/test_traditional_edges.py`
- Outputs:
  - `data/processed/part1_traditional_val.csv` (her iki çözünürlük)
  - `data/processed/part1_traditional_test.csv` (yalnızca seçilen çözünürlük)
  - `reports/part1_traditional_selection.md`

**Interfaces:**
- Consumes: `oriented_crop`, `load_dexined`, `dexined_edges`, `mae`
- Produces:
  - `clahe(img_u8, clip=2.0, tiles=8) -> np.ndarray`
  - `binarize(edge_u8, thr=100) -> np.ndarray[bool]` (kenar = `edge < thr`)
  - `locate_roi(img_u8, template_u8) -> tuple[int,int,int,int]` (`cv2.matchTemplate`, `TM_CCOEFF_NORMED`)
  - `region_bounds(width: int, roi) -> list[tuple[int,int]]`: Algoritma 1, adım 1–9'daki 8 bölge.
  - `trace_femur_tibia(edges_bool, roi, gap_benchmark_px) -> pd.DataFrame[col, femur_y, tibia_y, interpolated]`: Algoritma 1–4.
  - `compartment_minima(trace, regions, mm_per_px) -> dict(medial_min_mm, lateral_min_mm)`

    Yön kuralı: kırpıntılar `oriented_crop` ile hizalandığı için medial = r6–r8 (sağ), lateral = r1–r3 (sol). r4–r5 dahil edilmez.
  - `measure_jsw_traditional(crop_file, knee, out_px, model, template, gap_benchmark_mm) -> dict`

    `out_px ∈ {1000, 224}`. 224'te `mm_per_px = 140 / 224`, 1000'de `0.14`.

- [ ] **Step 1: Algoritmalar için başarısız testler.** Küçük elle çizilmiş ikili dizilerle:
  - `test_trace_two_parallel_lines_gives_constant_gap`: y=20 ve y=30'da iki yatay çizgi → her sütunda `tibia_y − femur_y == 10`.
  - `test_trace_interpolates_missing_femur_segment`: femur çizgisinde 5 sütunluk boşluk → o sütunlarda `interpolated == True` ve `femur_y == 20` (r2/r7 kuralı).
  - `test_trace_rejects_sporadic_noise`: çizgiler arasında 2 piksellik izole nokta → izlemeyi bozmaz.
  - `test_compartment_minima_uses_medial_right`: sağ yarıda boşluk 6 px, sol yarıda 9 px → `medial_min_mm == 6 * mm_per_px`.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** `edges.py`'de Algoritma 1–4'ü makaledeki adımlara sadık uygula. Bölge sınırları, eğim desenleri (r1/r8 inen, r2/r7 düz, r3/r6 çıkan), `gap_allowed = gap/2` ve "2·gap_benchmark" pencereleri makaledeki gibi olmalı. Makalede belirsiz kalan her nokta için bir kod yorumu yaz; aynı notları `reports/part1_traditional_selection.md`'ye de ekle.
- [ ] **Step 4:** PASS.
- [ ] **Step 5:** `scripts/13_traditional_jsw.py` yaz ve çalıştır. Sırasıyla:
  1. **Şablon:** train kümesindeki KL 0 dizlerden `knee_id` sırasına göre ilk 50'sinin, aynalanmış kırpıntılarının merkezdeki 70 × 30 mm bölgesinin ortalaması (benim kararım; rapora yazılır).
  2. **`gap_benchmark_mm`:** train KL 0 dizlerinde OAI `mcmjsw` medyanı (makaledeki "minimum benchmark" karşılığı).
  3. **val** dizlerinde her iki çözünürlükle ölç. Medial min mm'nin OAI `mcmjsw`'ye MAE'sini hesapla. Düşük olan çözünürlüğü seç ve rapora yaz.
  4. Yalnızca seçilen çözünürlükle **test** dizlerini ölç, CSV'ye yaz. Bu betik test metriği **hesaplamaz**.
- [ ] **Step 6:** `research_log`'a seçimi ve val MAE değerlerini ekle (etiket: **Yöntem**).

### Task 6: CNN ile mm JSW regresyonu ve çapraz üretim

**Files:**
- Create: `kneeoa/jsw_model.py`, `scripts/14_train_jsw_model.py`, `tests/test_jsw_model.py`
- Outputs:
  - `data/models/jsw_cnn/full.pt`, `data/models/jsw_cnn/fold{0..4}.pt`
  - `data/processed/part1_cnn_preds.csv`: `knee_id, split, source ∈ {full, fold0..4}`, 17 tahmin (mm), `lateral_min_pred = min(ljsw700…ljsw900)`
  - `data/processed/part1_cnn_embed.npz`: `knee_id`, 512 boyutlu temsil
  - `reports/part1_training.md`: kayıp eğrileri, seçilen epok

**Interfaces:**
- Consumes: `TARGETS`, `oriented_crop`, `subject_folds`, `mae`
- Produces:
  - `KneeCropDataset(df, size=512, train: bool)`. Kurallar:
    - 0,28 mm/px (512 px); merkezdeki %60'tan alınan yüzde 1–99 ile normalizasyon; 3 kanal.
    - Artırma yalnızca `train=True`'da: ±5° döndürme, ±3 mm kaydırma, parlaklık/kontrast ±%10. **Yatay aynalama yok.**
  - `JSWRegressor(n_out=17)`: torchvision `resnet34` (ImageNet ağırlıkları) + `Linear(512, 17)`. `forward` → `(pred, embed512)`.
  - `masked_smooth_l1(pred, target, mask) -> torch.Tensor`: yalnızca maskesi 1 olan elemanların ortalaması.
  - `fit(train_df, val_df, cfg) -> (model, history)`. Kurallar:
    - Hedefler train ortalaması ve std'siyle standartlaştırılır.
    - AdamW, lr 3e-4, ağırlık çürümesi 1e-4, batch 32.
    - En fazla 40 epok; val'de `mcmjsw` MAE'si 5 epok iyileşmezse durur; en iyi epok saklanır.
    - Cihaz MPS, yoksa CPU.
  - `predict(model, df) -> (pd.DataFrame, np.ndarray)`: mm tahminleri + temsil.

- [ ] **Step 1: Testler:**
  - `test_masked_loss_ignores_masked_entries`: mask=0 olan elemanı değiştirmek kaybı değiştirmez.
  - `test_regressor_output_shapes`: girdi `(2,3,512,512)` → `(2,17)` ve `(2,512)`.
  - `test_dataset_has_no_horizontal_flip`: `train=True` iken aynı örnek 20 kez çekildiğinde, sol yarı ortalamasının sağ yarı ortalamasına oranı işaret değiştirmez. Girdi gerçek bir kırpıntıdır; sol ve sağ kenar parlaklığı belirgin farklı olan bir diz seçilir.
- [ ] **Step 2:** FAIL → uygula → PASS.
- [ ] **Step 3:** `scripts/14_train_jsw_model.py`'yi arka planda çalıştır (tahmini süre saatler). Adımlar:
  1. `full` modeli: train ile eğit, val ile durdur. val ve test dizilerini tahmin et; test için yalnızca tahmin üretilir, metrik hesaplanmaz.
  2. **Çapraz üretim:** train hastaları `subject_folds(k=5)` ile bölünür. Her kat için bir model kalan 4 katla eğitilir (durdurma için val kullanılır) ve yalnızca kendi katındaki dizileri tahmin eder. Böylece her train dizisinin tahmini, onu görmemiş bir modelden gelir.
  3. Tahmin ve temsilleri kaydet.
- [ ] **Step 4:** `research_log`'a eğitim özetini ve val MAE'sini ekle (etiket: **Yöntem**).

### Task 7: Parça 1 değerlendirmesi (test, tek sefer)

**Files:**
- Create: `scripts/15_evaluate_part1.py`, `tests/test_part1_eval.py`
- Outputs: `reports/part1_jsw_measurement.md`, `reports/figures/part1_bland_altman_{cnn,traditional}.png`, `reports/figures/part1_scatter.png`

**Interfaces:**
- Consumes: `part1_cnn_preds.csv` (source `full`), `part1_traditional_test.csv`, `jsw_labels_v00.csv`, Task 1 metrikleri
- Produces: `evaluate_part1(labels, cnn, trad, images) -> dict` (rapor için tüm tablolar)

- [ ] **Step 1:** `test_evaluate_part1_uses_only_test_split` yaz: girdiye val satırları eklemek sonucu değiştirmemeli. FAIL → uygula → PASS.
- [ ] **Step 2:** Betiği çalıştır. Raporda olması gerekenler:
  - **Ana tablo:** Medial mJSW için iki yöntemin MAE, RMSE, r, CCC ve Bland–Altman değerleri, aynı test dizilerinde (her iki yöntemin değeri olan dizilerde).
  - **Lateral:** Yaklaşık lateral minimum (`ljsw` profilinin minimumu) için aynı metrikler.
  - **CNN:** 16 profil noktasının her biri için MAE.
  - **Alt gruplar:** KL (0–1, 2, 3–4) ve cihaz/modalite.
  - **Fark testi:** `paired_bootstrap(..., stat=mae, groups=src_subject_id)` ile MAE farkı ve %95 güven aralığı.
  - **Başarı kararı** (tasarım 7.5): fark aralığı 0'ı içermemeli **ve** CCC(CNN) ≥ 0,80. Karar "SAĞLANDI" ya da "SAĞLANMADI" olarak açıkça yazılır.
  - Kemik kemiğe (`mjswbb == 1`) dizler ayrı satırda raporlanır.
- [ ] **Step 3:** `research_log`'a sonuçları ekle (etiket: **Ana bulgu adayı**).

### Task 8: Parça 2 kohortu ve özellik setleri

**Files:**
- Create: `kneeoa/prognosis.py`, `scripts/16_build_prognosis_cohort.py`, `tests/test_prognosis.py`
- Outputs: `data/processed/part2_cohort.csv`, `data/processed/part2_features.csv`, `reports/part2_cohort.md`

**Interfaces:**
- Consumes:
  - `jsw_labels_v00.csv`, `knees_v00_ml.csv`, `feature_dictionary.csv`
  - `oai_kxrquantjsw01.txt` (V06), `part1_cnn_preds.csv`, `part1_cnn_embed.npz`
- Produces:
  - `build_cohort(...) -> pd.DataFrame[knee_id, src_subject_id, split, mjsw0, mjsw48, delta_mm, event]`

    Kurallar:
    - V00 ve V06 proje 16 `mcmjsw` var; `mjsw0 > 0`; `mjswbb != 1`; `crop_usable`.
    - `delta_mm = mjsw48 − mjsw0`; `event = delta_mm <= -0.7`.
    - Beklenen satır sayısı ≈ 4.894; event ≈ 1.212.
  - `g_features(cohort, preds, embed) -> pd.DataFrame`
    - Train dizileri için `source` fold kayıtları, val/test için `full`.
    - 17 mm tahmini + `lateral_min_pred` + PCA 10 bileşen (yalnızca train temsilleriyle fit edilir).
  - `feature_sets(columns) -> dict[str, list[str]]`, anahtarlar `"A", "A+G", "B", "B+G"`:
    - A = `feature_dictionary` içindeki 23 `clinical_feature` + `age_at_image` + `sex`
    - B = A + uzman baseline ölçümleri: `mcmjsw`, medial ve lateral profil, `xrkl`, OARSI JSN/osteofit, `ftangle`, `bmang`
    - G = `g_features` sütunları

- [ ] **Step 1: Testler:**
  - `test_feature_sets_exclude_followup_and_target`: hiçbir sette `mjsw48`, `delta_mm`, `event` ya da V06 kökenli sütun olmamalı.
  - `test_feature_sets_nested`: A ⊂ B, A ⊂ A+G, B ⊂ B+G; A+G ∖ A = B+G ∖ B = G.
  - `test_cohort_rules`: elle yazılmış birkaç satırla `mjsw0 == 0` ve `mjswbb == 1` dizler dışlanmalı, `event` eşiği −0,7 olmalı.
  - `test_g_features_train_rows_come_from_folds`: train satırlarının kaynağı `fold*` olmalı.
- [ ] **Step 2:** FAIL → uygula → PASS.
- [ ] **Step 3:** Betiği çalıştır. Raporda kohort sayıları ve bölüm başına event oranları yer alır.

### Task 9: Parça 2 modelleri ve değerlendirmesi

**Files:**
- Create: `scripts/17_prognosis_models.py`, `tests/test_prognosis_models.py`
- Modify: `kneeoa/prognosis.py`
- Outputs: `reports/part2_prognosis.md`, `reports/figures/part2_roc.png`, `reports/figures/part2_calibration.png`, `reports/figures/part2_importance.png`

**Interfaces:**
- Consumes: `part2_cohort.csv`, `part2_features.csv`, `feature_sets`, Task 1 metrikleri
- Produces:
  - `make_model(kind: Literal["linear","gbm"], task: Literal["bin","reg"]) -> sklearn Pipeline`
    - `linear` için: train'de öğrenilen medyan doldurma + eksiklik göstergesi + standartlaştırma + `LogisticRegression` ya da `Ridge`.
    - `gbm` için: `HistGradientBoostingClassifier` ya da `HistGradientBoostingRegressor`.
    - Kategorik sütunlar (`sex, race, ethnicity, site, e_cohort`) one-hot kodlanır.
  - `tune(kind, task, X, y, groups) -> Pipeline`: train içinde `GroupKFold(5)`; küçük sabit ızgara (C ya da alpha ∈ {0.01, 0.1, 1, 10}; gbm `max_depth ∈ {3, None}`, `learning_rate ∈ {0.05, 0.1}`).

- [ ] **Step 1:** `test_tune_never_sees_val_or_test` yaz: `tune`'a yalnızca train satırları geçirildiğini, çağrı kaydıyla doğrula. FAIL → uygula → PASS.
- [ ] **Step 2:** Betiği yaz ve çalıştır. Dört setin her biri ve iki görev (bin, reg) için:
  1. Her iki tür (`linear`, `gbm`) train'de ayarlanır.
  2. **val**'de iyi olan tür seçilir (bin: AUC, reg: MAE). Seçimler rapora yazılır.
  3. Seçilen model train+val ile değil, **yalnızca train** ile fit edilir.
  4. **test** bir kez tahmin edilir.
- [ ] **Step 3:** Rapor:
  - **Ana tablo:** AUC, PR-AUC, Brier, MAE, R² (4 set × 2 görev).
  - **Eşleştirilmiş farklar:** Hasta düzeyinde bootstrap ile ΔAUC ve ΔMAE için dört karşılaştırma:
    - **B+G − B (ana soru)**
    - A+G − A
    - A+G − B
    - B − A
  - **Yorum** (tasarım 8.5):
    - B+G − B ΔAUC aralığı 0'ın üstündeyse: "Röntgen, uzman ölçümleri ve klinik bilgilerin ötesinde prognostik bilgi taşıyor."
    - Aralık 0'ı içeriyorsa: "Bu veride ek bilgi saptanmadı."
  - **Alt gruplar:** KL 0–1 ve KL ≥ 2.
  - **Kalibrasyon** eğrisi.
  - **Permütasyon önemi:** B+G, test, ilk 15 özellik; "ilişki" olarak etiketlenir.
- [ ] **Step 4: 0,7 mm eşiğinin kaynağını doğrula.** Literatürde OAI/FNIH ilerleme tanımını bul ve atıfı rapora ekle. Doğrulanamazsa rapora "kaynak doğrulanamadı" yaz.
- [ ] **Step 5:** `research_log`'a sonuçları ekle (etiket: **Ana bulgu adayı**). `README.md`'ye 12–17 betiklerini ve çıktılarını ekle.
