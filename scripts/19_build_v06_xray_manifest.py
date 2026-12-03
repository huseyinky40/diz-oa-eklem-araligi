"""Build a follow-up bilateral PA fixed-flexion knee X-ray download manifest for the Part 2 cohort.

--visit V06 (default): 48-month images for the follow-up (takip) experiment; every cohort patient must have one.
--visit V01: 12-month images for the early-progression experiment; patients without one are counted, not an error.

Inputs (all from NIH NDA):
  - data/raw/nda_package_<id>_metadata/image03.txt      image03 table of the visit's package
      V06: OAI48MonthImages (personal 1251256, shared 1229004); V01: OAI12MonthImages (personal 1251260, shared 1228998)
  - ~/NDA/nda-tools/downloadcmd/packages/<id>/package_file_metadata_<id>.txt
  - data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt  (project-16 barcodes of the visit = images the experts measured)
  - data/processed/part2_cohort.csv                     (patients of the Part 2 cohort)

Outputs:
  - data/manifests/<v06|v01>_bpa_knee_manifest.csv   one row per archive (at most one per cohort patient)
  - data/manifests/links_<v06|v01>_bpa_cohort.txt    s3 links for scripts/02_download_xrays.sh

Selection rule: image_modality == "X-Ray", image_description == "Bilateral PA Fixed Flexion Knee", patient in the
Part 2 cohort, and accession_number equal to a project-16 JSW barcode of the visit (the image the expert reading used).
"""
import argparse
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGES = {"V06": ("1251256", True), "V01": ("1251260", False)}   # visit -> (personal package, all patients required)
JSW = os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt")
COHORT = os.path.join(ROOT, "data/processed/part2_cohort.csv")
OUT = os.path.join(ROOT, "data/manifests")


def read_nda_table(path):
    # NDA data-structure files: row 1 = column names, row 2 = column descriptions
    return pd.read_csv(path, sep="\t", skiprows=[1], low_memory=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--visit", choices=sorted(PACKAGES), default="V06")
    visit = ap.parse_args().visit
    package, require_all = PACKAGES[visit]
    tag = visit.lower()
    img = read_nda_table(os.path.join(ROOT, f"data/raw/nda_package_{package}_metadata/image03.txt"))
    pkg = pd.read_csv(os.path.expanduser(f"~/NDA/nda-tools/downloadcmd/packages/{package}/package_file_metadata_{package}.txt"))
    jsw = read_nda_table(JSW)
    barcodes = set(jsw.loc[(jsw.visit == visit) & (jsw.readprj.astype(str) == "16"), "barcode"]
                   .dropna().astype("int64").astype(str))
    cohort = pd.read_csv(COHORT)

    sel = img[(img.image_modality == "X-Ray") & (img.image_description == "Bilateral PA Fixed Flexion Knee")
              & img.src_subject_id.isin(set(cohort.src_subject_id))].copy()
    sel["accession_number"] = sel.accession_number.astype("int64").astype(str)
    sel = sel[sel.accession_number.isin(barcodes)]
    if sel.src_subject_id.duplicated().any():
        raise SystemExit(f"more than one {visit} archive for a cohort patient")
    missing = set(cohort.src_subject_id) - set(sel.src_subject_id)
    if missing and require_all:
        raise SystemExit(f"{len(missing)} cohort patients have no {visit} archive with an expert-reading barcode")

    man = sel.merge(pkg, left_on="image_file", right_on="NDA_S3_URL", how="left", validate="one_to_one")
    if man.PACKAGE_FILE_ID.isna().any():
        raise SystemExit(f"{man.PACKAGE_FILE_ID.isna().sum()} selected images missing from package manifest")
    # As in the V00 package, NDA lists FILE_SIZE=1 for some complete archives; trust the size only when > 1.
    man["listed_size_is_placeholder"] = man.FILE_SIZE <= 1
    man = man.merge(cohort.groupby("src_subject_id").split.first().rename("split"), on="src_subject_id")

    cols = ["src_subject_id", "subjectkey", "visit", "interview_date", "sex", "ageyears", "split",
            "image_description", "image_modality", "accession_number", "image_extent1", "image_extent2",
            "image_resolution1", "image_resolution2", "photomet_interpret", "scanner_manufacturer_pd",
            "scanner_type_pd", "PACKAGE_FILE_ID", "NDA_S3_URL", "DOWNLOAD_ALIAS", "FILE_SIZE",
            "listed_size_is_placeholder"]
    man = man[cols].sort_values("src_subject_id")
    man.to_csv(os.path.join(OUT, f"{tag}_bpa_knee_manifest.csv"), index=False)
    with open(os.path.join(OUT, f"links_{tag}_bpa_cohort.txt"), "w") as f:
        f.write("\n".join(man.NDA_S3_URL) + "\n")

    known = man[~man.listed_size_is_placeholder]
    est = known.FILE_SIZE.sum() + man.listed_size_is_placeholder.sum() * known.FILE_SIZE.mean()
    print(f"{visit} bilateral PA archives for the Part 2 cohort: {len(man)} (patients {man.src_subject_id.nunique()}; "
          f"{len(missing)} cohort patients without one)")
    print("  by split:", man.split.value_counts().to_dict())
    print(f"  listed size {known.FILE_SIZE.sum() / 1e9:.2f} GB for {len(known)} archives; "
          f"{man.listed_size_is_placeholder.sum()} placeholders; estimated total {est / 1e9:.1f} GB")


if __name__ == "__main__":
    main()
