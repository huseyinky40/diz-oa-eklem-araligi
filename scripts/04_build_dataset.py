"""Match verified baseline knee X-rays to OAI labels and clinical data; write ML-ready tables.

Matching keys (all verified, never guessed):
  image  <-> subject : DICOM PatientID == image03.src_subject_id == clinical src_subject_id (OAI ID)
  image  <-> reading : image03.accession_number == kxr*.barcode ("Barcode of image analyzed")
  knee side          : kxr*.side, NDA dictionary: 1 = right, 2 = left
  bilateral layout   : patient's right knee on the image's left half (R/L lead markers, see QC report)

Reading-project choice (documented in reports/data_quality_report.md):
  KL / OARSI grades : readprj 15, fallback 37 when 15 is absent; 19A/19B (re-read study) not used
  JSW               : readprj 16; 20A-20D (re-reads) not used
  alignment (FTA)   : readprj 17 (only project)

Outputs in data/processed/:
  images_v00.csv            one row per verified image (patient, visit, files, acquisition info)
  knee_labels_v00.csv       one row per knee (image x side): KL, OARSI JSN/osteophytes, JSW, FTA
  knees_v00_ml.csv          knee labels + clinical features + subject-level split
  feature_dictionary.csv    every column: source table, description, role, level
  splits_v00.csv            subject-level train/val/test assignment
and data/processed/unmatched_records.csv
"""
import json
import os
import re

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIN = os.path.join(ROOT, "data/raw/OAIKneeClinical2026")
DICT = os.path.join(ROOT, "data/raw/nda_data_dictionaries")
OUT = os.path.join(ROOT, "data/processed")
REPORTS = os.path.join(ROOT, "reports")
SEED = 2026
SPLIT_FRACTIONS = {"train": 0.70, "val": 0.15, "test": 0.15}
SIDE_NAME = {1: "R", 2: "L"}

SQ_LABELS = ["xrkl", "xrjsm", "xrjsl", "xrostm", "xrostl", "xrosfm", "xrosfl", "xrsctm", "xrsctl",
             "xrscfm", "xrscfl", "xrattm", "xrattl", "xrcytm", "xrcytl", "xrcyfm", "xrcyfl", "xrchm", "xrchl"]
JSW_COLS = ["mcmjsw", "xmjsw", "jsw150", "jsw175", "jsw200", "jsw225", "jsw250", "jsw275", "jsw300",
            "ljsw700", "ljsw725", "ljsw750", "ljsw775", "ljsw800", "ljsw825", "ljsw850", "ljsw875", "ljsw900",
            "nomjswx", "nommjsw", "nolmin", "mjswbb", "incplm", "incpll", "noljswx", "ltpmebe", "incstps",
            "impixsz", "bmang", "cfwdth", "tpcfds"]
ALIGN_COLS = ["ftangle", "ftaflag"]
FTB_COLS = ["bti_h0", "bti_h1", "bti_h2", "bti_v0", "bti_v1", "bti_v2"]

# subject-level clinical features at V00: table -> columns
SUBJECT_FEATURES = {
    "oai_enrollee01": ["race", "ethnicity", "site", "e_cohort"],
    "oai_oarisk01": ["bmi", "height_av", "weight_met", "famhxkr"],
    "oai_koos_womac01": ["koos_qol"],
    "oai_sf1201": ["physical", "mental"],
    "oai_pase01": ["pase"],
    "oai_ces_d01": ["cesd"],
    "oai_physfunct01": ["w20mpace", "w400mtim", "cspace"],
}
# knee-specific clinical features at V00: output name -> (table, right column, left column)
KNEE_FEATURES = {
    "womac_pain": ("oai_koos_womac01", "womac_pain_right", "womac_pain_left"),
    "womac_stiffness": ("oai_koos_womac01", "womac_stiffness_right", "womac_stiffness_left"),
    "womac_disability": ("oai_koos_womac01", "womac_disability_right", "womac_disability_left"),
    "womac_total": ("oai_koos_womac01", "womac_total_right", "womac_total_left"),
    "koos_pain": ("oai_koos_womac01", "koos_rkpain", "koos_lkpain"),
    "koos_symptoms": ("oai_koos_womac01", "koos_rksymptoms", "koos_lksymptoms"),
    "knee_surgery_ever": ("oai_oarisk01", "ksurgr", "ksurgl"),
}
MISSING_RX = re.compile(r"(-?\d+(?:\.\d+)?)\s*=\s*[^;]*?(?:missing|not collected|no data|not applicable|not asked|"
                        r"refused|don.t know|incomplete|not done|not performed|not expected)", re.I)


def dictionary(table):
    with open(os.path.join(DICT, f"{table}.json")) as f:
        return {e["name"]: e for e in json.load(f)["dataElements"]}


def read_table(table, visit="V00"):
    t = pd.read_csv(os.path.join(CLIN, f"{table}.txt"), sep="\t", skiprows=[1], low_memory=False)
    t = t[t.visit == visit].copy() if visit else t
    # documented missing-value codes, per column, from the official dictionary
    for col, e in dictionary(table).items():
        if col in t.columns and pd.api.types.is_numeric_dtype(t[col]):
            codes = [float(c) for c in MISSING_RX.findall(str(e.get("notes") or ""))]
            if codes:
                t.loc[t[col].isin(codes), col] = np.nan
    return t


def pick_reading(t, primary, fallback=None):
    """One reading per (subject, side): the primary project, else the fallback project."""
    t = t.copy()
    t["readprj"] = t.readprj.astype(str)
    order = {primary: 0, **({fallback: 1} if fallback else {})}
    t = t[t.readprj.isin(order)]
    t["_o"] = t.readprj.map(order)
    t = t.sort_values("_o").drop_duplicates(["src_subject_id", "side"]).drop(columns="_o")
    t["barcode"] = t.barcode.astype("int64").astype(str)
    return t


def describe(table, col):
    return str(dictionary(table).get(col, {}).get("description", ""))


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(REPORTS, exist_ok=True)
    man = pd.read_csv(os.path.join(ROOT, "data/manifests/baseline_bpa_knee_manifest.csv"), dtype={"accession_number": str})
    ver = pd.read_csv(os.path.join(ROOT, "data/manifests/xray_archive_verification.csv"), dtype={"accession_number": str})
    img = man.merge(ver[["DOWNLOAD_ALIAS", "status", "dicom_file", "modality", "manufacturer", "rows", "columns",
                         "bits_stored", "photometric", "pixel_spacing_mm", "study_date"]], on="DOWNLOAD_ALIAS", how="left")
    unmatched = []
    for r in img[img.status != "ok"].itertuples():
        unmatched.append({"record_type": "image", "src_subject_id": r.src_subject_id, "side": "",
                          "accession_number": r.accession_number, "reason": f"image not verified: {r.status}"})
    img = img[img.status == "ok"].copy()
    img["image_date"] = pd.to_datetime(img.study_date.astype("Int64").astype(str), format="%Y%m%d")
    images = img[["src_subject_id", "subjectkey", "visit", "accession_number", "image_date", "sex", "ageyears",
                  "image_description", "modality", "manufacturer", "rows", "columns", "bits_stored", "photometric",
                  "pixel_spacing_mm", "study", "dicom_file", "DOWNLOAD_ALIAS", "NDA_S3_URL"]].rename(
        columns={"DOWNLOAD_ALIAS": "archive_file", "NDA_S3_URL": "nda_s3_url", "ageyears": "age_at_image"})
    images["archive_file"] = "data/raw/nda_xray_archives/" + images.archive_file
    images.to_csv(os.path.join(OUT, "images_v00.csv"), index=False)

    # knee rows: every verified image contributes a right and a left knee
    knees = pd.concat([images[["src_subject_id", "accession_number"]].assign(side=s) for s in (1, 2)])
    knees["knee"] = knees.side.map(SIDE_NAME)
    knees["knee_id"] = knees.src_subject_id.astype(str) + "_" + knees.knee
    knees["image_half"] = knees.side.map({1: "left", 2: "right"})

    sq_all = read_table("oai_kxrsemiquant01")
    sq = pick_reading(sq_all, "15", "37")
    kl_reads = sq_all[sq_all.readprj.astype(str).isin(["15", "37", "42"])].groupby(["src_subject_id", "side"]).xrkl
    reads = pd.DataFrame({"n_kl_reads": kl_reads.count(), "kl_reads_disagree": kl_reads.nunique() > 1}).reset_index()
    jsw = pick_reading(read_table("oai_kxrquantjsw01"), "16")
    align = pick_reading(read_table("oai_xralign01"), "17")
    ftb_t = read_table("oai_kxrquant_ftb01")
    ftb = ftb_t.sort_values("readprj").drop_duplicates(["src_subject_id", "side"]).copy()
    ftb["barcode"] = ftb.barcode.astype("int64").astype(str)

    def attach(base, t, cols, prefix, name):
        t = t[["src_subject_id", "side", "barcode", "readprj"] + cols].rename(
            columns={"barcode": f"{prefix}barcode", "readprj": f"{prefix}readprj"})
        out = base.merge(t, on=["src_subject_id", "side"], how="left")
        bad = out[f"{prefix}barcode"].notna() & (out[f"{prefix}barcode"] != out.accession_number)
        for r in out[bad].itertuples():
            unmatched.append({"record_type": name, "src_subject_id": r.src_subject_id, "side": SIDE_NAME[r.side],
                              "accession_number": r.accession_number,
                              "reason": f"{name} reading refers to another image barcode"})
        out.loc[bad, cols] = np.nan
        return out.drop(columns=[f"{prefix}barcode"])

    knees = attach(knees, sq, SQ_LABELS, "sq_", "semiquant")
    knees = knees.merge(reads, on=["src_subject_id", "side"], how="left")
    knees = attach(knees, jsw, JSW_COLS, "jsw_", "jsw")
    knees = attach(knees, align, ALIGN_COLS, "align_", "alignment")
    knees = attach(knees, ftb, FTB_COLS, "ftb_", "fractal_texture")
    knees.rename(columns={"sq_readprj": "kl_readprj", "jsw_readprj": "jsw_readprj"}, inplace=True)
    knees["kl_readprj"] = knees.kl_readprj.astype("string")
    knees = knees.drop(columns=["align_readprj", "ftb_readprj"])
    knees.to_csv(os.path.join(OUT, "knee_labels_v00.csv"), index=False)

    # readings whose image is not among the verified images
    for name, t in (("semiquant", sq), ("jsw", jsw)):
        miss = t[~t.barcode.isin(set(images.accession_number))]
        for r in miss.itertuples():
            unmatched.append({"record_type": name, "src_subject_id": r.src_subject_id, "side": SIDE_NAME.get(r.side, r.side),
                              "accession_number": r.barcode, "reason": f"{name} reading has no verified image"})
    for r in knees[knees.xrkl.isna()].itertuples():
        unmatched.append({"record_type": "knee", "src_subject_id": r.src_subject_id, "side": r.knee,
                          "accession_number": r.accession_number, "reason": "verified image, no KL reading for this knee"})

    # clinical features (V00)
    clin = images[["src_subject_id", "image_date", "sex", "age_at_image"]].copy()
    fdict = []
    for table, cols in SUBJECT_FEATURES.items():
        t = read_table(table)[["src_subject_id", "interview_date"] + cols].drop_duplicates("src_subject_id")
        t = t.rename(columns={"interview_date": f"_date_{table}"})
        clin = clin.merge(t, on="src_subject_id", how="left")
        fdict += [{"column": c, "source_table": table, "description": describe(table, c), "role": "clinical_feature",
                   "level": "subject"} for c in cols]
    v00 = pd.to_datetime(clin["_date_oai_enrollee01"], format="%m/%d/%Y")
    clin["days_image_to_v00_visit"] = (v00 - clin.image_date).dt.days
    clin = clin.drop(columns=[c for c in clin.columns if c.startswith("_date_")] + ["image_date"])

    ml = knees.merge(clin, on="src_subject_id", how="left")
    for out_col, (table, rcol, lcol) in KNEE_FEATURES.items():
        t = read_table(table)[["src_subject_id", rcol, lcol]].drop_duplicates("src_subject_id")
        ml = ml.merge(t, on="src_subject_id", how="left")
        ml[out_col] = np.where(ml.side == 1, ml[rcol], ml[lcol])
        ml = ml.drop(columns=[rcol, lcol])
        fdict.append({"column": out_col, "source_table": table, "role": "clinical_feature", "level": "knee",
                      "description": f"{describe(table, rcol)} / {describe(table, lcol)} (value of this knee's side)"})

    # subject-level split, stratified by the subject's worst KL grade. Computed over every subject in
    # the manifest (not only downloaded ones) so a subject's split never changes as downloads complete.
    subj = man[["src_subject_id"]].drop_duplicates().merge(
        sq.groupby("src_subject_id").xrkl.max().rename("subject_max_kl").reset_index(), on="src_subject_id", how="left")
    subj = subj.sort_values("src_subject_id").reset_index(drop=True)
    subj["stratum"] = subj.subject_max_kl.fillna(-1).astype(int)
    rng = np.random.default_rng(SEED)
    subj["split"] = ""
    for _, g in subj.groupby("stratum"):
        idx = rng.permutation(g.index.to_numpy())
        n_train = int(round(len(idx) * SPLIT_FRACTIONS["train"]))
        n_val = int(round(len(idx) * SPLIT_FRACTIONS["val"]))
        subj.loc[idx[:n_train], "split"] = "train"
        subj.loc[idx[n_train:n_train + n_val], "split"] = "val"
        subj.loc[idx[n_train + n_val:], "split"] = "test"
    subj[["src_subject_id", "subject_max_kl", "split"]].to_csv(os.path.join(OUT, "splits_v00.csv"), index=False)
    ml = ml.merge(subj[["src_subject_id", "split"]], on="src_subject_id", how="left")
    assert ml.groupby("src_subject_id").split.nunique().max() == 1, "subject appears in more than one split"
    ml.to_csv(os.path.join(OUT, "knees_v00_ml.csv"), index=False)

    # feature dictionary
    roles = {**{c: ("label", "oai_kxrsemiquant01") for c in SQ_LABELS},
             **{c: ("radiographic_measurement", "oai_kxrquantjsw01") for c in JSW_COLS},
             **{c: ("radiographic_measurement", "oai_xralign01") for c in ALIGN_COLS},
             **{c: ("radiographic_measurement", "oai_kxrquant_ftb01") for c in FTB_COLS}}
    for c, (role, table) in roles.items():
        fdict.append({"column": c, "source_table": table, "description": describe(table, c), "role": role, "level": "knee"})
    ids = {"src_subject_id": "OAI participant ID", "accession_number": "image barcode (image03.accession_number)",
           "side": "1 = right, 2 = left (NDA dictionary)", "knee": "R/L", "knee_id": "subject_side",
           "image_half": "half of the bilateral image that shows this knee", "split": "subject-level split",
           "kl_readprj": "reading project of the KL/OARSI label", "jsw_readprj": "reading project of the JSW values",
           "n_kl_reads": "number of KL reads (projects 15/37/42)", "kl_reads_disagree": "KL differs between projects",
           "sex": "image03 sex", "age_at_image": "age in years at the X-ray",
           "days_image_to_v00_visit": "V00 clinic visit date minus X-ray date (days)"}
    fdict += [{"column": c, "source_table": "derived", "description": d, "role": "id_or_meta", "level": "knee"}
              for c, d in ids.items()]
    pd.DataFrame(fdict).drop_duplicates("column").to_csv(os.path.join(OUT, "feature_dictionary.csv"), index=False)

    pd.DataFrame(unmatched).to_csv(os.path.join(ROOT, "data/processed/unmatched_records.csv"), index=False)
    print(f"images={len(images)} subjects={images.src_subject_id.nunique()} knees={len(knees)}")
    print(f"knees with KL={knees.xrkl.notna().sum()} medialJSN={knees.xrjsm.notna().sum()} "
          f"lateralJSN={knees.xrjsl.notna().sum()} mJSW={knees.mcmjsw.notna().sum()}")
    print(ml.groupby("split").agg(subjects=("src_subject_id", "nunique"), knees=("knee_id", "size")).to_string())
    print(pd.DataFrame(unmatched).reason.value_counts().to_string() if unmatched else "no unmatched records")


if __name__ == "__main__":
    main()
