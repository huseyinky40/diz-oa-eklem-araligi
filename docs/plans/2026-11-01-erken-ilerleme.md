# Erken ilerleme deneyi — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Parça 1'in CNN'i ve makale tarifiyle yazdığımız geleneksel yöntem, Parça 2 kohortunun 12. ay (V01) röntgenlerini ölçecek. CNN'in 0–12 ay değişiminin, 12–48 ay ilerlemesinin tahminine B'nin ötesinde katkısı ön kayıttaki ölçütle değerlendirilecek.

**Architecture:**
- V01 dosya yolları `kneeoa/visits.py`'de (eklendi). Veri betikleri (03, 05, 08, 09, 10, 20) `--visit V01` kazanır; V00 ve V06 davranışı değişmez.
- Saf fonksiyonlar `kneeoa/erken.py`'de: sonuç, değişim özellikleri, tahmin kümesi, karar cümleleri.
- `scripts/26_erken_measure.py` ölçümleri, `scripts/27_erken_evaluate.py` modelleri ve raporu üretir. Tahmin modelleri `kneeoa.prognosis.select_and_predict`, ölçüm uyumu `kneeoa.takip` fonksiyonlarıyla kurulur.

**Tech Stack:** Python 3.13 (`.venv`), PyTorch (MPS), OpenCV, pydicom, pandas, scikit-learn, matplotlib, pytest.

**Spec:** `docs/design/2026-11-01-erken-ilerleme-tasarim.md` (ön kayıt, kullanıcı 2026-11-01'de onayladı). Uygulayıcı bu belgeyi de okumalıdır.

## Global Constraints

- **Hiçbir ayar, eşik, dışlama ya da model kararı 12. ay ölçümleriyle uzman değerleri karşılaştırılarak verilmez.** Kırpma ve taraf düzeltmeleri yalnızca etiketsiz görsel kontrole dayanır. Test bir kez, en sonda değerlendirilir.
- **CNN yeniden eğitilmez.** Her diz iki ziyarette aynı modelle ölçülür: train dizleri kendi kat modeliyle (`fold0..4`), val ve test dizleri `full` ile (`kneeoa.takip.model_sources`). V00 tahminleri `data/processed/part1_cnn_preds.csv`'den.
- **Ham ölçek:** `ham = kırpıntı ölçeği × impixsz / piksel aralığı`, her ziyaret kendi değerleriyle (`kneeoa.takip.to_raw`).
- **Geleneksel yöntem:** 100 mm / 224 piksel, `farther_tibia=True`. Referanslar `reference_from_train` ile train KL 0 V00 dizlerinden. V00 ölçümü `takip_measurements.csv`'deki `trad0_med_alg3`.
- **Olay:** `(E48 − E12) ≤ −0,7 mm`; fark 3 ondalığa yuvarlanır (`build_cohort` gibi). Duyarlılık: `(E48 − E24) ≤ −0,7 mm`. Sonucu eksik olan diz olay da olay-dışı da sayılmaz.
- **Birincil sonuç:** testte AUC(B + ΔC) − AUC(B), `paired_bootstrap(..., auc)`, hasta düzeyinde, 2.000 tekrar, tohum 2026. Yorum, tasarım §11'deki üç cümleden biri, kelimesi kelimesine.
- **Dosyalar:** V00 ve V06 çıktıları ezilmez. V01 çıktıları `*_v01*`, `crop_qc_v01`, `side_qc_v01`, `erken_*` yollarına yazılır.
- **Komutlar:** betikler `.venv/bin/python -I scripts/...`, testler `.venv/bin/python -m pytest -q`.
- **Git:** commit yalnızca kullanıcı isteyince. Her görev yeşil test takımı ve `docs/research_log.md` kaydıyla biter. Kullanıcıya dönük her metin Türkçe.

## Review Focus

1. **12. ay okuması eksik olan dizin "ilerlemedi" sayılması** (NaN → False): olay oranını ve AUC'yi bozar. → Task 1, `test_missing_reading_is_not_a_non_event`.
2. **−0,7 mm sınırında kayan nokta hatası:** 4,0 − 4,7 = −0,7000000000000002. Yuvarlama olmazsa sınırdaki dizler rastgele tarafa düşer. → Task 1, `test_event_boundary_is_inclusive`.
3. **Ziyaretler arası ölçek oranı farkı** (V00 Swissray 1,116): her ziyaret kendi oranıyla çevrilmezse sahte değişim çıkar. → Task 1, `test_change_uses_each_visits_ratio`.
4. **Modellerin farklı dizlerde karşılaştırılması:** B ile B + ΔC aynı satırlarda kurulup aynı test dizlerinde karşılaştırılmalı. → Task 1, `test_prediction_set_needs_cnn_change_and_12m_reading`.
5. **Bir train dizinin V01'de `full` modelle ölçülmesi** (sızıntı). → Task 4, betik 21'deki `bad` denetiminin aynısı; varsa `SystemExit`.

---

### Task 1: Saf fonksiyonlar (`kneeoa/erken.py`)

**Files:**
- Create: `kneeoa/erken.py`, `tests/test_erken.py`

**Interfaces:**
- Consumes: `kneeoa.takip.to_raw`, `kneeoa.takip.EVENT_MM` (−0,7).
- Produces:
  - `expert_reading(jsw_raw: DataFrame, visit: str, name: str) -> DataFrame`: sütunlar `src_subject_id, side, <name>`. Proje 16, `nommjsw != 1`, `mcmjsw` dolu; (hasta, taraf) başına tek satır.
  - `add_outcomes(df) -> DataFrame`: `mjsw12, mjsw24, mjsw48` sütunlarından `d12_48`, `d24_48` (3 ondalık) ve `event_12_48`, `event_24_48` (pandas `boolean`, fark eksikse `<NA>`).
  - `add_changes(df) -> DataFrame`: `d12_cnn` = `to_raw(cnn1_mcmjsw, impixsz1, spacing1) − to_raw(cnn0_mcmjsw, impixsz0, spacing0)`; `d12_trad` aynı formülle `trad1_med_alg3`, `trad0_med_alg3`'ten; `d12_expert = mjsw12 − mjsw0`.
  - `prediction_set(df) -> DataFrame`: `mjsw12` ve `d12_cnn` dolu satırlar.
  - `interpret_early(lo: float, hi: float) -> str`: tasarım §11'in üç cümlesi.

- [ ] **Step 1: Başarısız testleri yaz** (`tests/test_erken.py`)

```python
def test_event_boundary_is_inclusive():
    d = add_outcomes(pd.DataFrame({"mjsw12": [4.7, 4.6], "mjsw24": [4.5, 4.5], "mjsw48": [4.0, 4.0]}))
    assert d.d12_48.tolist() == [-0.7, -0.6] and d.event_12_48.tolist() == [True, False]

def test_missing_reading_is_not_a_non_event():
    d = add_outcomes(pd.DataFrame({"mjsw12": [np.nan], "mjsw24": [4.5], "mjsw48": [4.0]}))
    assert d.event_12_48.isna().all() and d.event_24_48.tolist() == [False]

def test_change_uses_each_visits_ratio():
    d = add_changes(pd.DataFrame({"cnn0_mcmjsw": [4.0], "impixsz0": [0.1116], "spacing0": [0.1],
                                  "cnn1_mcmjsw": [4.0], "impixsz1": [0.1], "spacing1": [0.1],
                                  "trad0_med_alg3": [np.nan], "trad1_med_alg3": [3.0], "mjsw0": [5.0], "mjsw12": [4.9]}))
    assert d.d12_cnn.iloc[0] == pytest.approx(-0.464) and np.isnan(d.d12_trad.iloc[0])
    assert d.d12_expert.iloc[0] == pytest.approx(-0.1)

def test_prediction_set_needs_cnn_change_and_12m_reading():
    d = pd.DataFrame({"mjsw12": [4.0, np.nan, 4.0], "d12_cnn": [0.1, 0.1, np.nan]})
    assert prediction_set(d).index.tolist() == [0]

def test_expert_reading_keeps_project_16_measurable_rows():
    raw = pd.DataFrame({"src_subject_id": [1, 1, 2, 3], "side": [1, 1, 1, 1], "visit": ["V01"] * 4,
                        "readprj": ["16", "20A", "16", 16], "nommjsw": [np.nan, np.nan, 1, 0],
                        "mcmjsw": [4.1, 9.9, 3.0, 5.0]})
    r = expert_reading(raw, "V01", "mjsw12")
    assert r.src_subject_id.tolist() == [1, 3] and r.mjsw12.tolist() == [4.1, 5.0]

def test_interpret_early_covers_three_cases():
    assert interpret_early(0.01, 0.05).startswith("CNN'in ilk yıl ölçtüğü değişim")
    assert interpret_early(-0.01, 0.02) == "Bu veride CNN'in ilk yıl değişim ölçümünün ek katkısı gösterilemedi."
    assert interpret_early(-0.05, -0.01).endswith("B + ΔC, B'den anlamlı ölçüde kötü.")
```

- [ ] **Step 2:** `.venv/bin/python -m pytest tests/test_erken.py -q` → FAIL (ImportError).
- [ ] **Step 3: `kneeoa/erken.py`'yi yaz.** Karar cümleleri tasarım §11'den kelimesi kelimesine.
- [ ] **Step 4:** `.venv/bin/python -m pytest -q` → hepsi PASS.
- [ ] **Step 5:** `research_log` kaydı.

### Task 2: Veri betiklerine V01

**Files:**
- Modify:
  - `scripts/03_verify_archives.py`, `08_crop_knees.py`, `09_crop_qc_sheets.py`, `10_apply_crop_review.py`: `--visit` seçeneklerine V01.
  - `scripts/05_side_marker_qc.py`: belge metninde V01.
  - `scripts/09_crop_qc_sheets.py`: üretici başına 32 rastgele kırpıntı kuralı V00 dışındaki her ziyarete uygulanır (`a.visit != "V00"`).
  - `scripts/10_apply_crop_review.py`: rapor başlığında V01 için "— 12. ay (V01)".
  - `scripts/20_build_images_v06.py`: `--visit` (varsayılan V06, seçenekler V06/V01); ziyarete göre `visit_paths`.
  - `scripts/02_download_xrays.sh`: kullanım notuna V01 bağlantı dosyası. **İndirme sürerken bu dosyaya dokunulmaz** (zsh çalışan betiği satır satır okur).

- [ ] **Step 1:** Değişiklikleri yap.
- [ ] **Step 2: V06 için gerilemenin olmadığını doğrula.** `images_v06.csv` yedeklenir, `20 --visit V06` çalıştırılır, `cmp` ile birebir aynı olmalı. Değilse yedek geri konur.
- [ ] **Step 3:** `pytest -q` yeşil; `research_log` kaydı.

### Task 3: V01 arşivleri, görüntü tablosu, kırpıntılar ve görsel kontrol (indirme bitince)

**Interfaces:**
- Produces: `data/manifests/xray_archive_verification_v01.csv`, `data/processed/images_v01.csv`, `data/processed/knee_crops_v01/`, `knee_crops_v01.csv` (`crop_usable` dahil).

- [ ] **Step 1:** İndirme günlüğü 0 hata ve 2.699 arşiv göstermeli. Eksik varsa `02` betiği aynı argümanlarla yeniden çalıştırılır (bittiklerini atlar).
- [ ] **Step 2:** `03 --visit V01` → 2.699/2.699 `ok`. Sorunlu arşiv varsa sayısı ve nedeni kaydedilir.
- [ ] **Step 3:** `20 --visit V01` → 2.699 satır.
- [ ] **Step 4:** `08 --visit V01 > logs/08_crop_knees_v01.log 2>&1` → 5.398 kırpıntı.
- [ ] **Step 5: Taraf kontrolü:** `05_side_marker_qc.py 3 2026 "" V01`; kontak sayfalarına bakılır. Bir cihazda `right` çıkarsa dur, cihaz kuralını düzelt, kaydet.
- [ ] **Step 6: Kırpma kontrolü:** `09 --visit V01`; işaretlilerin hepsi ve üretici başına 32 rastgele kırpıntı görsel olarak incelenir; `10 --visit V01`. İşaretsiz rastgele örneklemde hata oranı %5'i aşarsa dur.
- [ ] **Step 7:** `pytest -q` yeşil; `research_log` kaydı (arşiv, cihaz, taraf, kırpma hata oranı, `crop_usable` sayısı).

### Task 4: Ölçümler (`scripts/26_erken_measure.py`)

**Interfaces:**
- Consumes: `visit_paths("V01")`, `model_sources`, `load_trained`, `predict`, `reference_from_train`, `measure_jsw_traditional`, `takip_measurements.csv` (`trad0_med_alg3`, `impixsz0`, `spacing0`).
- Produces: `data/processed/erken_measurements.csv`, kohort dizisi başına bir satır. Sütunlar: `knee_id, src_subject_id, split, source, side, knee, impixsz0, spacing0, impixsz1, spacing1, manufacturer1, modality1, usable0, usable1, cnn0_<TARGETS>, cnn1_<TARGETS>, trad0_med_alg3, trad1_med_alg3, mjsw0, mjsw48`.

- [ ] **Step 1: Betiği yaz.** `scripts/21_takip_measure.py` örnek alınır:
  - aynı `bad` sızıntı denetimi;
  - CNN V01, `source` grubuna göre;
  - **etiketsiz kapı:** üretici başına (eksik üretici "unknown") ortanca |cnn1 − cnn0| ≤ 1,0 mm, aşılırsa `SystemExit`;
  - V01 `impixsz / spacing` oranının üreticiye göre ortancası yazdırılır;
  - geleneksel yöntem yalnızca V01'de ve yalnızca `farther_tibia=True` ile, `usable0 & usable1` dizlerde.
- [ ] **Step 2:** `.venv/bin/python -I scripts/26_erken_measure.py > logs/26_erken_measure.log 2>&1`. Beklenen: kapı geçer; kapsam sayıları yazılır.
- [ ] **Step 3:** `pytest -q` yeşil; `research_log` kaydı (kapı, oran, kapsam). Uzman değerleriyle karşılaştırma bu görevde yapılmaz.

### Task 5: Değerlendirme ve rapor (`scripts/27_erken_evaluate.py`)

**Interfaces:**
- Consumes: Task 1 fonksiyonları; `part2_features.csv` (`src_subject_id`, `part2_cohort.csv`'den eklenir); `feature_sets`, `select_and_predict`, `paired_bootstrap`, `auc`; `kneeoa.takip` içindeki `change_agreement`, `srm`, `head_to_head`.
- Produces: `reports/erken_ilerleme.md`, `reports/figures/erken_roc.png`, `reports/figures/erken_degisim_dagilim.png`.

- [ ] **Step 1: Betiği yaz.** Tasarım §9–§11 sırasıyla:
  - E12 ve E24, `expert_reading`; sonuç `add_outcomes`, değişimler `add_changes`; tahmin kümesi `prediction_set`.
  - Modeller (sütunlar `feature_sets` + değişim sütunu): `B`, `B+ΔC`, `B+ΔE`, `A+G`, `A+G+ΔC`. Her biri `select_and_predict(feats, y, cols, "bin")` ile, aynı tahmin kümesinde.
  - **Birincil:** `paired_bootstrap(y_test, p["B+ΔC"], p["B"], groups, auc)` → `interpret_early`.
  - İkincil 1–6 tasarım §11'deki gibi. 24–48 modelleri E24'ü olan satırlarda yeniden kurulur. `B+ΔT` geleneksel alt kümesinin train dizleriyle kurulur.
  - Raporda: tanımlar, kapsam tablosu, model tablosu (tür, val AUC, test AUC), farklar tablosu (Δ, %95 GA), ölçüm uyumu tablosu, sınırlılıklar (tasarım §12).
- [ ] **Step 2:** Betiği çalıştır. Birincil sonuç ve karar cümlesi kaydedilir.
- [ ] **Step 3:** `pytest -q` yeşil; `research_log` ve `README` güncellenir.

### Task 6: Son öz inceleme

- [ ] **Step 1:** Ön kayıt, kod ve rapor karşılaştırılır: her §11 maddesinin raporda olduğu, eşik ve kararların değişmediği, test dizlerinin seçime girmediği.
- [ ] **Step 2:** Bulgular sınıflandırılır; önemli olanlar test önce yazılarak düzeltilir, küçükler deftere yazılır.
- [ ] **Step 3:** Kullanıcıya Türkçe özet; commit sorulur.
