"""Build the baseline (V00) bilateral PA fixed-flexion knee X-ray download manifest.

Inputs (all downloaded from NIH NDA, package OAIBaselineImages, personal ID 1251006):
  - data/raw/nda_package_1251006_metadata/image03.txt   NDA image03 table (one row per image archive)
  - ~/NDA/nda-tools/downloadcmd/packages/1251006/package_file_metadata_1251006.txt
  - data/raw/OAIKneeClinical2026/oai_kxrsemiquant01.txt / oai_kxrquantjsw01.txt  (label availability)
  - data/manifests/OAI_Baseline_Xray_Candidates.csv (earlier 727-archive subset, kept for reference)

Outputs:
  - data/manifests/baseline_bpa_knee_manifest.csv   one row per bilateral PA knee X-ray archive
  - data/manifests/links_baseline_bpa_727.txt       s3 links of the earlier 727-archive subset
  - data/manifests/links_baseline_bpa_all.txt       s3 links of all baseline bilateral PA knee X-rays

Selection rule: image03.image_modality == "X-Ray" and image_description == "Bilateral PA Fixed Flexion Knee".
"""
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE03 = os.path.join(ROOT, "data/raw/nda_package_1251006_metadata/image03.txt")
PKG_META = os.path.expanduser("~/NDA/nda-tools/downloadcmd/packages/1251006/package_file_metadata_1251006.txt")
CLIN = os.path.join(ROOT, "data/raw/OAIKneeClinical2026")
SUBSET_727 = os.path.join(ROOT, "data/manifests/OAI_Baseline_Xray_Candidates.csv")
OUT = os.path.join(ROOT, "data/manifests")


def read_nda_table(path):
    # NDA data-structure files: row 1 = column names, row 2 = column descriptions
    return pd.read_csv(path, sep="\t", skiprows=[1], low_memory=False)


def barcodes(table, visit="V00"):
    t = read_nda_table(os.path.join(CLIN, table))
    return set(t.loc[t.visit == visit, "barcode"].dropna().astype("int64").astype(str))


def main():
    img = read_nda_table(IMAGE03)
    pkg = pd.read_csv(PKG_META)

    sel = img[(img.image_modality == "X-Ray") & (img.image_description == "Bilateral PA Fixed Flexion Knee")]
    man = sel.merge(pkg, left_on="image_file", right_on="NDA_S3_URL", how="left", validate="one_to_one")
    if man.PACKAGE_FILE_ID.isna().any():
        raise SystemExit(f"{man.PACKAGE_FILE_ID.isna().sum()} selected images missing from package manifest")

    man["accession_number"] = man.accession_number.astype("int64").astype(str)
    man["has_kl_reading_v00"] = man.accession_number.isin(barcodes("oai_kxrsemiquant01.txt"))
    man["has_jsw_reading_v00"] = man.accession_number.isin(barcodes("oai_kxrquantjsw01.txt"))
    # NDA lists FILE_SIZE=1 for some archives that are in fact complete images (verified by gzip/tar),
    # so the listed size is only trusted when > 1.
    man["listed_size_is_placeholder"] = man.FILE_SIZE <= 1
    subset = set(pd.read_csv(SUBSET_727).NDA_S3_URL) if os.path.exists(SUBSET_727) else set()
    man["in_727_subset"] = man.NDA_S3_URL.isin(subset)

    cols = ["src_subject_id", "subjectkey", "visit", "interview_date", "sex", "ageyears", "study",
            "comments_misc", "image_description", "image_modality", "accession_number",
            "image_extent1", "image_extent2", "image_resolution1", "image_resolution2",
            "photomet_interpret", "scanner_manufacturer_pd", "scanner_type_pd",
            "PACKAGE_FILE_ID", "NDA_S3_URL", "DOWNLOAD_ALIAS", "FILE_SIZE",
            "listed_size_is_placeholder", "has_kl_reading_v00", "has_jsw_reading_v00", "in_727_subset"]
    man = man[cols].sort_values("src_subject_id")
    man.to_csv(os.path.join(OUT, "baseline_bpa_knee_manifest.csv"), index=False)

    with open(os.path.join(OUT, "links_baseline_bpa_all.txt"), "w") as f:
        f.write("\n".join(man.NDA_S3_URL) + "\n")
    with open(os.path.join(OUT, "links_baseline_bpa_727.txt"), "w") as f:
        f.write("\n".join(man.loc[man.in_727_subset, "NDA_S3_URL"]) + "\n")

    known = man[~man.listed_size_is_placeholder]
    print(f"bilateral PA knee X-rays: {len(man)} archives, {man.src_subject_id.nunique()} subjects")
    print(f"  listed size (excluding {man.listed_size_is_placeholder.sum()} placeholders): {known.FILE_SIZE.sum() / 1e9:.2f} GB")
    print(f"  with V00 KL reading: {man.has_kl_reading_v00.sum()}, with V00 JSW reading: {man.has_jsw_reading_v00.sum()}")
    print(f"  in 727 subset: {man.in_727_subset.sum()}")


if __name__ == "__main__":
    main()
