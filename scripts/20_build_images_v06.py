"""Follow-up image table in the layout of images_v00.csv: --visit V06 (default, takip experiment) or V01 (erken).

Inputs:  data/manifests/<v06|v01>_bpa_knee_manifest.csv (scripts/19), data/manifests/xray_archive_verification_<v06|v01>.csv
         (scripts/03 --visit <visit>). Only archives verified "ok" are used.
Output:  data/processed/images_<v06|v01>.csv, one row per image (= per Part 2 cohort patient with an image)
"""
import argparse
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.visits import visit_paths  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--visit", choices=["V01", "V06"], default="V06")
    visit = ap.parse_args().visit
    p = visit_paths(visit)
    man = pd.read_csv(p["manifest"], dtype={"accession_number": str})
    ver = pd.read_csv(p["verification"], dtype={"accession_number": str})
    ver = ver[ver.status == "ok"]
    img = man[["src_subject_id", "subjectkey", "visit", "accession_number", "split", "DOWNLOAD_ALIAS"]].merge(
        ver[["DOWNLOAD_ALIAS", "dicom_file", "manufacturer", "modality", "rows", "columns", "bits_stored",
             "photometric", "pixel_spacing_mm", "study_date"]], on="DOWNLOAD_ALIAS", validate="1:1")
    if img.src_subject_id.duplicated().any() or img.dicom_file.isna().any():
        raise SystemExit(f"duplicate patient or missing DICOM in the {visit} image table")
    if len(img) != len(man):
        raise SystemExit(f"{len(man) - len(img)} manifest archives are not verified ok")
    img["manufacturer"] = img.manufacturer.str.strip('"')
    img = img.rename(columns={"study_date": "image_date"}).sort_values("src_subject_id")
    img.to_csv(p["images"], index=False)
    print(f"{visit} images: {len(img)} (patients {img.src_subject_id.nunique()})")
    print(img.groupby(["manufacturer", "modality"]).size().to_string())


if __name__ == "__main__":
    main()
