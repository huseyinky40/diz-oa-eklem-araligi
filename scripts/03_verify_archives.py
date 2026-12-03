"""Verify downloaded X-ray archives and extract their DICOM images.

For every archive in the visit's manifest (--visit V00: data/manifests/baseline_bpa_knee_manifest.csv,
--visit V06: data/manifests/v06_bpa_knee_manifest.csv, --visit V01: data/manifests/v01_bpa_knee_manifest.csv):
  1. exists in data/raw/nda_xray_archives/<DOWNLOAD_ALIAS>, size equals the listed NDA size
     (NDA lists FILE_SIZE=1 for some complete archives, so size is only compared when listed > 1)
  2. gzip + tar integrity (every member is read to the end)
  3. exactly one DICOM member, extracted to data/interim/xray_dicom_<visit>/<subject>_<accession>.dcm
     (originals in the .tar.gz are never modified)
  4. DICOM header agrees with the NDA image03 record: PatientID == src_subject_id,
     AccessionNumber == accession_number, SeriesDescription, BodyPartExamined == KNEE, Modality CR/DX/RG
  5. pixel data decodes and matches Rows x Columns

Outputs:
  data/manifests/xray_archive_verification.csv      (V00) one row per archive with every check
  data/manifests/xray_archive_verification_v06.csv  (V06)
  data/manifests/xray_archive_verification_v01.csv  (V01)
Re-running only re-checks archives whose result is missing or not "ok" (use --all to redo everything).
"""
import argparse
import os
import sys
import tarfile

import numpy as np
import pandas as pd
import pydicom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.visits import visit_paths  # noqa: E402

ARCHIVES = os.path.join(ROOT, "data/raw/nda_xray_archives")
EXPECTED_SERIES = "Bilateral PA Fixed Flexion Knee"


def verify(row, dicom_out):
    rec = {"DOWNLOAD_ALIAS": row.DOWNLOAD_ALIAS, "src_subject_id": row.src_subject_id,
           "accession_number": str(row.accession_number)}
    path = os.path.join(ARCHIVES, row.DOWNLOAD_ALIAS)
    if not os.path.isfile(path):
        rec["status"] = "partial" if os.path.isfile(path + ".partial") else "missing"
        return rec
    size = os.path.getsize(path)
    rec["local_size"] = size
    rec["size_check"] = "unlisted" if row.FILE_SIZE <= 1 else ("ok" if size == row.FILE_SIZE else "mismatch")
    if rec["size_check"] == "mismatch":
        rec["status"] = "size_mismatch"
        return rec

    dcm_name = f"{row.src_subject_id}_{row.accession_number}.dcm"
    dcm_path = os.path.join(dicom_out, dcm_name)
    try:
        with tarfile.open(path, "r:gz") as tf:
            files = [m for m in tf.getmembers() if m.isfile()]
            rec["n_members"] = len(files)
            if len(files) != 1:
                rec["status"] = "unexpected_member_count"
                return rec
            data = tf.extractfile(files[0]).read()
            rec["member_name"] = files[0].name
            rec["member_size"] = len(data)
    except (tarfile.TarError, EOFError, OSError) as e:
        rec["status"] = "corrupt_archive"
        rec["error"] = f"{type(e).__name__}: {e}"
        return rec

    os.makedirs(dicom_out, exist_ok=True)
    tmp = dcm_path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, dcm_path)
    rec["dicom_file"] = os.path.relpath(dcm_path, ROOT)

    try:
        ds = pydicom.dcmread(dcm_path)
        arr = ds.pixel_array
    except Exception as e:  # pydicom raises many types for unreadable files
        rec["status"] = "unreadable_dicom"
        rec["error"] = f"{type(e).__name__}: {e}"
        return rec

    spacing = getattr(ds, "PixelSpacing", None) or getattr(ds, "ImagerPixelSpacing", None)
    rec.update({
        "modality": getattr(ds, "Modality", ""),
        "body_part": getattr(ds, "BodyPartExamined", ""),
        "series_description": getattr(ds, "SeriesDescription", ""),
        "study_description": getattr(ds, "StudyDescription", ""),
        "dicom_patient_id": str(getattr(ds, "PatientID", "")),
        "dicom_accession": str(getattr(ds, "AccessionNumber", "")),
        "study_date": str(getattr(ds, "StudyDate", "")),
        "manufacturer": getattr(ds, "Manufacturer", ""),
        "rows": int(ds.Rows), "columns": int(ds.Columns),
        "bits_stored": int(getattr(ds, "BitsStored", 0)),
        "photometric": getattr(ds, "PhotometricInterpretation", ""),
        "pixel_spacing_mm": float(spacing[0]) if spacing else np.nan,
        "transfer_syntax": str(ds.file_meta.TransferSyntaxUID),
        "pixel_min": int(arr.min()), "pixel_max": int(arr.max()),
    })
    problems = []
    if rec["dicom_patient_id"] != str(row.src_subject_id):
        problems.append("patient_id")
    if rec["dicom_accession"].lstrip("0") != str(row.accession_number).lstrip("0"):
        problems.append("accession")
    if rec["series_description"] != EXPECTED_SERIES:
        problems.append("series_description")
    if rec["body_part"].upper() != "KNEE":
        problems.append("body_part")
    # RG = digitised conventional film/screen radiograph (DICOM defined term); CR/DX = computed/digital
    if rec["modality"] not in ("CR", "DX", "RG"):
        problems.append("modality")
    if arr.shape != (rec["rows"], rec["columns"]):
        problems.append("pixel_shape")
    if rec["pixel_max"] == rec["pixel_min"]:
        problems.append("blank_pixels")
    rec["header_problems"] = ";".join(problems)
    rec["status"] = "ok" if not problems else "header_mismatch"
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="re-verify every archive")
    ap.add_argument("--visit", choices=["V00", "V01", "V06"], default="V00")
    a = ap.parse_args()
    p = visit_paths(a.visit)
    MANIFEST, dicom_out, REPORT = p["manifest"], p["dicom"], p["verification"]

    man = pd.read_csv(MANIFEST, dtype={"accession_number": str})
    prev = pd.read_csv(REPORT, dtype={"accession_number": str}) if os.path.exists(REPORT) and not a.all else None
    done = set(prev.loc[prev.status == "ok", "DOWNLOAD_ALIAS"]) if prev is not None else set()

    todo = man[~man.DOWNLOAD_ALIAS.isin(done)]
    print(f"verifying {len(todo)} archives ({len(done)} already ok)")
    recs = []
    for i, row in enumerate(todo.itertuples(index=False), 1):
        recs.append(verify(row, dicom_out))
        if i % 250 == 0:
            print(f"  {i}/{len(todo)}")
    new = pd.DataFrame(recs)
    out = pd.concat([prev[prev.DOWNLOAD_ALIAS.isin(done)], new]) if prev is not None else new
    out = out.set_index("DOWNLOAD_ALIAS").loc[man.DOWNLOAD_ALIAS].reset_index()
    out.to_csv(REPORT, index=False)
    print(out.status.value_counts().to_string())


if __name__ == "__main__":
    main()
