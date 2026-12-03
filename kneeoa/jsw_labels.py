"""Part 1 reference labels: OAI baseline JSW (project 16) matched to usable knee crops.

Targets are expressed in crop-scale mm: raw OAI value x scale_factor, with
scale_factor = native DICOM pixel spacing / OAI impixsz. Raw values are kept as raw_<target>.
"""
import numpy as np
import pandas as pd

MEDIAL = ["jsw150", "jsw175", "jsw200", "jsw225", "jsw250", "jsw275", "jsw300"]
LATERAL = ["ljsw700", "ljsw725", "ljsw750", "ljsw775", "ljsw800", "ljsw825", "ljsw850", "ljsw875", "ljsw900"]
TARGETS = ["mcmjsw"] + MEDIAL + LATERAL
FLAGS = ["mjswbb", "nommjsw", "nomjswx", "noljswx", "incplm", "incpll"]


def _read(src):
    if isinstance(src, pd.DataFrame):
        return src.copy()
    if str(src).endswith(".txt"):  # NDA structure file: row 2 holds column descriptions
        return pd.read_csv(src, sep="\t", skiprows=[1], low_memory=False)
    return pd.read_csv(src)


def build_jsw_labels(jsw_txt, crops_csv, splits) -> pd.DataFrame:
    jsw = _read(jsw_txt)
    jsw = jsw[(jsw.visit == "V00") & (jsw.readprj.astype(str) == "16")]
    jsw = jsw.drop_duplicates(["src_subject_id", "side"])
    crops = _read(crops_csv)
    crops = crops[crops.crop_usable.astype(bool)]
    d = crops[["knee_id", "src_subject_id", "side", "knee", "crop_file", "native_spacing_mm", "accession_number"]].merge(
        jsw[["src_subject_id", "side", "barcode", "impixsz"] + TARGETS + FLAGS], on=["src_subject_id", "side"])
    # the reading must refer to the same image as the crop
    d = d[d.barcode.astype("int64").astype(str) == d.accession_number.astype("int64").astype(str)]
    d = d.merge(_read(splits)[["src_subject_id", "split"]], on="src_subject_id")

    d["scale_factor"] = d.native_spacing_mm / d.impixsz
    for t in TARGETS:
        d[f"raw_{t}"] = d[t]
        d[t] = d[t] * d.scale_factor
    flag = {t: "nommjsw" for t in ["mcmjsw"]} | {t: "nomjswx" for t in MEDIAL} | {t: "noljswx" for t in LATERAL}
    for t in TARGETS:
        d[f"mask_{t}"] = ((d[t].notna()) & (d[flag[t]].fillna(0) != 1)).astype(int)
    cols = (["knee_id", "src_subject_id", "side", "knee", "split", "crop_file"] + TARGETS
            + [f"mask_{t}" for t in TARGETS] + [f"raw_{t}" for t in TARGETS] + FLAGS
            + ["impixsz", "native_spacing_mm", "scale_factor"])
    return d[cols].sort_values("knee_id").reset_index(drop=True)


def scale_check(labels: pd.DataFrame) -> dict:
    r = (labels.impixsz / labels.native_spacing_mm).dropna()
    return {"median_ratio": float(r.median()), "p05": float(r.quantile(.05)), "p95": float(r.quantile(.95)),
            "n": int(r.size)}
