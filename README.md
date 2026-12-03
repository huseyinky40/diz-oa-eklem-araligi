# Measuring the Knee Joint Space with Deep Learning

**Special Project in Computer Engineering** — Department of Computer Engineering, Faculty of Engineering, Istanbul Arel University
Supervisor: Assoc. Prof. Dr. Pınar Karadayı ATAŞ · November 2026

## Group members

| Name | Student number |
|---|---|
| Cansu Kesici | 220303045 |
| Hüseyin Kaya | 220303036 |
| Ada Şevval Sari | 220303023 |

## Project

We measure the knee joint space width (JSW) in millimetres on knee X-rays of patients with knee osteoarthritis. We re-implemented the training-free, rule-based method of our reference paper from its description: Helaly et al., *Quantifying features from X-ray images to assess early stage knee osteoarthritis*, Med Biol Eng Comput 2025, [doi:10.1007/s11517-025-03405-y](https://doi.org/10.1007/s11517-025-03405-y). We compared it on the same data with our own method, a CNN (ResNet-34) that measures the JSW in millimetres at 17 points. The success rule of every experiment was written before its results were seen (`docs/design/`).

| Metric (test knees) | CNN | Paper's method |
|---|---|---|
| Single measurement error (mm) | **0.18** | 1.01–1.21 |
| 4-year change agreement (CCC) | **0.92** | 0.25 |
| 1-year change agreement (CCC) | **0.86** | 0.13 |
| JSN class accuracy | **88%** | 44% |
| KL grade accuracy (grades 1–4) | **62%** | 33% |

Further experiments:
- A "not sure" score from the disagreement of six CNN models.
- The "shared-image trap" in the 12-month experiment.
- Validation in OAI clinical sites the model never saw.
- Location of the narrowing along the joint.
- Link with knee pain.
- 4-year progression prediction.
- Grad-CAM heat maps.

## Documents

- [`docs_pdf/report_en.pdf`](docs_pdf/report_en.pdf): The project report. The five figures that show OAI X-ray images are removed from this public version, because the NDA data use terms do not allow us to publish them.
- `reports/`: The result report and charts of each experiment.
- `docs/`: The pre-registered experiment designs (`design/`), the implementation plans (`plans/`) and the research log (`research_log.md`).

## Dataset

The data are **not** in this repository. They are about 88 GB of X-rays and clinical tables, and the NIH NDA Data Use Certification does not allow redistribution.

- **Source:** Osteoarthritis Initiative (OAI), NIMH Data Archive (NDA), OAI collection **2343**: <https://nda.nih.gov/oai>
- **Access:** An NDA account and an approved Data Use Certification are needed. The packages and the file selection we used are listed below in "Data sources" and "Image selection".
- Example patient IDs in the code are masked as `9XXXXXX`.

## Installation and tests

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
```

Without the data, most tests pass. A few tests that need the `data/` folder fail or are skipped.

## Acknowledgment

Data used in the preparation of this project were obtained from the NIMH Data Archive (NDA), Osteoarthritis Initiative collection (2343). The OAI is a public-private partnership comprised of five contracts (N01-AR-2-2258; N01-AR-2-2259; N01-AR-2-2260; N01-AR-2-2261; N01-AR-2-2262) funded by the National Institutes of Health and conducted by the OAI Study Investigators. This work does not necessarily reflect the opinions or views of the OAI investigators, the NIH, or the private funding partners.

---

# Technical details

## Data sources (all from NIH NDA, OAI collection 2343)

| Source | NDA package | Content | Local path |
|---|---|---|---|
| Clinical + radiographic tables | `OAIKneeClinical2026` (ID 1250987) | 21 OAI data structures (KL/OARSI scores, JSW, alignment, demographics, pain, function, risk, ...) | `data/raw/OAIKneeClinical2026/` |
| Image record table | `image03.txt` in `OAIBaselineImages` (personal ID 1251006, shared 1228997) | Modality, description and accession of 93,091 baseline image archives | `data/raw/nda_package_1251006_metadata/` |
| Knee X-rays | `OAIBaselineImages` (1251006) | Selected `.tar.gz` archives (one DICOM each) | `data/raw/nda_xray_archives/image03/00m/...` |
| 48-month image record table | `image03.txt` in `OAI48MonthImages` (personal ID 1251256, shared 1229004) | 68,202 image archives, all V06 (48 months) | `data/raw/nda_package_1251256_metadata/` |
| 12-month image record table | `image03.txt` in `OAI12MonthImages` (personal ID 1251260, shared 1228998) | 64,932 image archives, all V01 (12 months) | `data/raw/nda_package_1251260_metadata/` |
| 48-month knee X-rays (follow-up experiment) | `OAI48MonthImages` (1251256) | 2,826 bilateral PA archives of the Part 2 cohort | `data/raw/nda_xray_archives/image03/48m/...` |
| Data dictionaries | NDA Data Dictionary API (public) | Variable descriptions, value ranges, missing-value codes | `data/raw/nda_data_dictionaries/` |

No raw data file is ever changed; everything derived is written to separate folders. The data are covered by the NDA Data Use Certification: the `data/` and `logs/` folders must not be shared or pushed to GitHub (`.gitignore` prevents it).

## Image selection — why and how

The NDA web interface (OPTION FOUR / image03) has no bulk filter for X-rays. Instead, we used the `image03.txt` table that is already inside the `OAIBaselineImages` package:

1. `image_modality == "X-Ray"` and `image_description == "Bilateral PA Fixed Flexion Knee"` → **4,794 archives, 4,794 participants** (V00 / 00m).
2. The `image_file` S3 path of these records matches the `NDA_S3_URL` in the package manifest (`package_file_metadata_1251006.txt`) one to one.
3. `image03.accession_number` is the same as the `barcode` ("Barcode of image analyzed") in the KL and JSW tables. All 4,506 KL barcodes and all 3,469 JSW barcodes of V00 match an image; patient IDs agree 100%.
4. The older subset of 727 archives (from denizlab/oai-xray-tkr-klg) is fully contained in these 4,794.

The NDA manifest lists 124 archives with a size of `1` byte. We checked that the downloaded files have their real size and pass the gzip/tar test; the value is a metadata error, not an empty file.

## Folder structure

```
data/                               (not in the repository: NDA data, created locally)
  raw/OAIKneeClinical2026/          clinical package (never changed)
  raw/nda_package_1251006_metadata/ image03.txt
  raw/nda_data_dictionaries/        official NDA data dictionaries (JSON)
  raw/nda_xray_archives/            original .tar.gz archives downloaded from NDA
  manifests/                        download manifests, S3 link lists, verification results
  interim/xray_dicom_v00/           DICOMs extracted from the archives (<OAI_ID>_<accession>.dcm)
  processed/                        matched, ML-ready tables (unmatched records: unmatched_records.csv)
  processed/knee_crops_v00/         a 140 × 140 mm crop per knee (16-bit PNG, 1000 × 1000, 0.14 mm/pixel)
  processed/knee_crops_v00_thumbs/  320 px previews (for viewing only)
  processed/knee_crops_v00_preview/ 640 px previews (for viewing only)
  processed/crop_viewer/index.html  local review page: shows every knee with its labels
reports/                            experiment reports and charts, data quality report, crop QC summaries
logs/                               logs of long runs (not in the repository)
kneeoa/                             library (CNN, the paper's method, statistics)
scripts/                            re-runnable pipeline (00–36)
tests/                              automated tests
docs/                               designs (design/), plans (plans/), research log
docs_pdf/                           project report (PDF)
```

## Running the pipeline

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -I scripts/00_fetch_data_dictionaries.py     # NDA data dictionaries (public API)
.venv/bin/python -I scripts/01_build_xray_manifest.py         # image03 → download manifest and link lists
scripts/02_download_xrays.sh data/manifests/links_baseline_bpa_all.txt 6 16   # download from NDA (resumable)
scripts/run_after_download.sh                                 # 03 verify → 04 match → 06 quality report → 07 final report
.venv/bin/python -I scripts/05_side_marker_qc.py 3            # right/left marker check sheets (visual)
.venv/bin/python -I scripts/08_crop_knees.py                  # crop every knee (skips existing; --force to redo)
.venv/bin/python -I scripts/09_crop_qc_sheets.py 192 2026     # crop check sheets (random + flagged)
.venv/bin/python -I scripts/10_apply_crop_review.py           # writes the visual decisions to the table, summary report
.venv/bin/python -I scripts/11_build_crop_viewer.py           # local review page + 640 px previews
.venv/bin/python -I scripts/12_build_jsw_labels.py            # Part 1 labels (OAI project 16 JSW, crop scale) + scale check
.venv/bin/python -I scripts/13_traditional_jsw.py             # the paper's traditional JSW pipeline: settings chosen on val, test measured
.venv/bin/python -I scripts/14_train_jsw_model.py             # CNN (full model + 5 fold models); takes hours, resumes where it stopped
.venv/bin/python -I scripts/15_evaluate_part1.py              # Part 1 test evaluation (test used once)
.venv/bin/python -I scripts/16_build_prognosis_cohort.py      # Part 2 cohort and feature sets (A, A+G, B, B+G)
.venv/bin/python -I scripts/17_prognosis_models.py            # Part 2 models, chosen on val, test used once
.venv/bin/python -I scripts/18_review_sensitivity_val.py      # extra analyses after review, train/val only
.venv/bin/python -I scripts/19_build_v06_xray_manifest.py     # follow-up: 48-month X-ray list of the cohort
scripts/02_download_xrays.sh data/manifests/links_v06_bpa_cohort.txt 4 16 1251256   # download the 48-month X-rays
.venv/bin/python -I scripts/03_verify_archives.py --visit V06   # verify the 48-month archives, extract the DICOMs
.venv/bin/python -I scripts/20_build_images_v06.py           # follow-up: V06 image table
.venv/bin/python -I scripts/08_crop_knees.py --visit V06       # follow-up: V06 knee crops (same algorithm as V00)
.venv/bin/python -I scripts/05_side_marker_qc.py 3 2026 "" V06 # follow-up: side marker check sheets (visual)
.venv/bin/python -I scripts/09_crop_qc_sheets.py --visit V06   # follow-up: crop check sheets (visual; review.csv is filled in)
.venv/bin/python -I scripts/10_apply_crop_review.py --visit V06
.venv/bin/python -I scripts/21_takip_measure.py                # follow-up: both visits measured with the CNN and the traditional method
.venv/bin/python -I scripts/22_takip_evaluate.py               # follow-up: change analysis and report
.venv/bin/python -I scripts/23_part1_alg3_test.py             # Part 1 extra analysis: traditional method with the Alg. 3 rule, test (second use)
.venv/bin/python -I scripts/24_reliability_measure.py         # uncertainty score: val/test measured with 6 models
.venv/bin/python -I scripts/25_reliability_evaluate.py        # uncertainty score: evaluation and report
.venv/bin/python -I scripts/19_build_v06_xray_manifest.py --visit V01  # 12-month (V01) download list (package 1251260)
.venv/bin/python -I scripts/26_erken_measure.py              # early progression: 12-month CNN and traditional measurement
.venv/bin/python -I scripts/27_erken_evaluate.py             # early progression: prediction models and report
.venv/bin/python -I scripts/28_profil_evaluate.py            # location of narrowing: 4-year profile change
.venv/bin/python -I scripts/29_degisim_guvenilirlik.py       # uncertainty score for change
.venv/bin/python -I scripts/30_agri_baglanti.py             # 4-year narrowing and WOMAC pain change
.venv/bin/python -I scripts/31_kl_jsn_measure.py            # KL/JSN: CNN features and the paper's method (test)
.venv/bin/python -I scripts/32_kl_jsn_evaluate.py           # KL/JSN: comparison in the paper's own metrics
.venv/bin/python -I scripts/33_isi_haritalari.py            # CNN heat maps (Grad-CAM)
.venv/bin/python -I scripts/34_merkez_disi_egitim.py        # leave-one-site-out: 5 CNNs (each without one site)
.venv/bin/python -I scripts/35_merkez_disi_degerlendirme.py # leave-one-site-out: evaluation and report
```

- `02_download_xrays.sh` uses the official `downloadcmd -dp <package> -t <links>` command (default package 1251006; for 48 months the 4th argument is 1251256). Only lines that start with `s3://` are read from the `-t` file and matched with `NDA_S3_URL` in the package manifest. Existing files are skipped, `.partial` files resume, and failed files are retried up to N times. `caffeinate` keeps the Mac awake.
- The first download attempt stopped halfway because the process was killed from outside. All six worker threads had left `.partial` files and the logs had no errors.
- NDA credentials are read from nda-tools' own configuration (`~/.NDATools/settings.cfg` + macOS Keychain). No script prints or stores a password or access key.

## Matching rules

| Link | Key | Evidence |
|---|---|---|
| Image ↔ patient | DICOM `PatientID` = `image03.src_subject_id` = clinical `src_subject_id` | `03_verify_archives.py` checks every image |
| Image ↔ KL/JSN/JSW reading | `image03.accession_number` = `barcode` (same as DICOM `AccessionNumber` without the leading 0) | `04_build_dataset.py` excludes and reports mismatches |
| Knee side | `side`: 1 = right, 2 = left | NDA data dictionary |
| Position in the bilateral image | The patient's right knee is on the left half of the image (`image_half`) | Sample check of the R/L lead markers (`reports/side_qc/`, not in the repository) |
| Reading project | KL/OARSI: `readprj` 15, else 37 (the 19A/19B re-reading study is not used). JSW: 16. FTA: 17 | Agreement between projects 15 and 37: 98.9% (see the quality report) |

## Output tables (`data/processed/`)

- `images_v00.csv`: image–patient–visit table (file paths, manufacturer, pixel spacing, date).
- `knee_labels_v00.csv`: two rows per image (right/left). KL, OARSI JSN (medial/lateral), osteophytes, sclerosis, cysts, attrition, chondrocalcinosis, mJSW in mm and the fixed-location JSW profile, JSW quality flags, femorotibial angle (FTA), fractal trabecular texture (if available).
- `knees_v00_ml.csv`: knee labels + V00 clinical features + patient-level split (`split`).
- `feature_dictionary.csv`: source table, description, role (`label`, `radiographic_measurement`, `clinical_feature`, `id_or_meta`) and level (patient/knee) of every column.
- `splits_v00.csv`: fixed train/val/test assignment of 4,794 patients. 70/15/15%, stratified by the patient's highest KL grade, seed 2026. Both knees of a patient are always in the same split.

## Knee crops (`08`–`11`)

- **Layout:** The left half of the bilateral X-ray belongs to the right knee, the right half to the left knee.
- **Joint line:** Found without training or labels. The lower edge of the femoral condyle (bright→dark) and the upper edge of the tibial plateau 2–6 mm below it (dark→bright) form a pair of horizontal edges in a row; the method searches for this pair. Candidates at the image border with no tissue above or below are treated as collimation artefacts; that area is excluded and the search is repeated.
- **Crop:** A 140 × 140 mm square centred on the joint, resampled to 1000 × 1000 pixels (0.14 mm/pixel; the same physical scale on every device). 16-bit PNG; MONOCHROME1 images are inverted so that bone is white. Crops are **not mirrored**. The `medial_side_in_crop` column says on which side of the crop the medial side is: on the right for a right knee, on the left for a left knee.
- **Checks:**
  - automatic flags (`auto_flags`);
  - a random sample of 192 unflagged knees: 192/192 correct;
  - all 198 flagged knees: 33 wrong.

  Wrong crops are marked with `crop_usable = False` and must be excluded from the experiments (27 knees with a KL grade). Details: `reports/crop_qc/crop_qc_summary.md`.
- **Model input:** The crop table is `data/processed/knee_crops_v00.csv`; it links to `knees_v00_ml.csv` by `knee_id`.

## Data leakage warnings (when building models)

- OARSI JSN/osteophyte scores, JSW and FTA **must not be used as inputs** for KL prediction. They are expert readings of the same image and are directly related to KL; see the `role` column in `feature_dictionary.csv`.
- Always split with `splits_v00.csv`; if other visits are added later, keep the patient-level assignment.
- Missing values are not filled in. Missing-value codes are set to NaN only in the columns where the NDA dictionary defines them. Imputation must be learned from the training set only.

## DICOM and conversion notes

- The originals are kept inside the `.tar.gz` files. `data/interim/xray_dicom_v00/` is an exact extracted copy.
- Images are 12/16-bit; converting to 8-bit PNG reduces the dynamic range. For model input, use 16-bit PNG or read directly from DICOM.
- Pixel spacing is 0.10–0.20 mm depending on the device. Resizing changes the mm/pixel ratio; measurements such as JSW must be converted to mm with `pixel_spacing_mm`. OAI's JSW values were computed with `impixsz`, without magnification correction.
- Some images are stored as `MONOCHROME1`; they must be inverted for viewing.
- The images contain de-identification masks (black rectangles) and R/L lead markers.
- The `Modality` value can be CR (computed radiography) or RG (digitized film/screen radiography).

## Part 1 and Part 2 (`12`–`17`)

- Design: `docs/design/2026-10-30-jsw-mm-ve-prognoz-tasarim.md`; implementation plan: `docs/plans/2026-10-30-jsw-mm-prognoz.md`; step-by-step record: `docs/research_log.md`.
- The split is fixed at patient level (`data/processed/splits_v00.csv`). All choices (the traditional method's settings, the CNN's early stopping, the model type in Part 2) are made on val; the test set is used once in each analysis.
- `14` writes the full training state to `data/models/jsw_cnn/<model>_last.pt` after every epoch. If it stops, restarting the same command reads the finished models from disk and resumes the unfinished one from its last epoch. Because it runs for a long time, start it independently of the session and keep the Mac open and charging (`caffeinate` does not prevent sleep when the lid is closed).
- Outputs of `14`: `part1_cnn_preds.csv` (val/test from the full model, train knees only from their own fold model) and `part1_cnn_embed.npz` (512-dimensional embedding; read with `allow_pickle=False`).
- The trained model weights are in `data/models/` and are not shared.

## Reports

- `reports/data_quality_report.md`: all numbers are generated automatically from the outputs.
- `data/processed/unmatched_records.csv`: unmatched or missing records and the reasons (not in the repository).
- `reports/side_qc/`: right/left marker check sheets (not in the repository, because they contain X-rays).
- `reports/FINAL_REPORT_TR.md`: summary of the data preparation process and its results.
- `reports/part1_traditional_selection.md`: settings selection (val) and behaviour of the paper's traditional method.
- `reports/part1_training.md`, `reports/part1_training_curves.png`: CNN training.
- `reports/part1_jsw_measurement.md` + `reports/figures/part1_*.png`: Part 1 test result (CNN and the traditional method).
- `reports/part2_cohort.md`: Part 2 cohort and feature sets.
- `reports/part2_prognosis.md` + `reports/figures/part2_*.png`: Part 2 test result (A, A+G, B, B+G).
- `reports/review_sensitivity_val.md`: extra analyses after an independent review (train and val only; test is not read).
- `reports/guvenilirlik_skoru.md` + `reports/figures/guvenilirlik_*.png`: a CNN that can say "not sure"; uncertainty score from the disagreement of 6 models, pre-registration `docs/design/2026-11-01-guvenilirlik-skoru-tasarim.md`.
- `reports/part1_traditional_alg3_ek.md`: Part 1 extra analysis; the traditional method with the paper's Algorithm 3 rule, second use of the test set.
- `reports/erken_ilerleme.md` + `reports/figures/erken_*.png`: early progression experiment with the 12-month X-rays; measurement of the first-year change and prediction of later progression (with the direction analysis added later), pre-registration `docs/design/2026-11-01-erken-ilerleme-tasarim.md`.
- `reports/merkez_disi_dogrulama.md`: leave-one-site-out validation (the CNN in an OAI site it never saw in training), pre-registration `docs/design/2026-11-02-merkez-disi-dogrulama-tasarim.md`.
- `reports/degisim_guvenilirlik.md`, `reports/agri_baglanti.md`, `reports/kl_jsn_karsilastirma.md`, `reports/isi_haritalari.md`: extra analyses (change uncertainty, pain link, the paper's JSN/KL metrics, heat maps), pre-registration `docs/design/2026-11-02-ek-analizler-tasarim.md`.
- `reports/profil_daralma.md` + `reports/figures/profil_degisim.png`: location of the narrowing along the joint (17-point profile change), pre-registration `docs/design/2026-11-01-profil-daralma-tasarim.md`.
- `reports/takip_change.md` + `reports/figures/takip_*.png`: follow-up experiment; the 4-year joint space change measured with the CNN and the traditional method, pre-registration `docs/design/2026-11-01-takip-deneyi-tasarim.md`.
