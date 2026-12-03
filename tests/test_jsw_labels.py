import cv2
import numpy as np
import pandas as pd
import pytest

from kneeoa.crops import oriented_crop
from kneeoa.jsw_labels import TARGETS, build_jsw_labels, scale_check

MED = ["jsw150", "jsw175", "jsw200", "jsw225", "jsw250", "jsw275", "jsw300"]
LAT = ["ljsw700", "ljsw725", "ljsw750", "ljsw775", "ljsw800", "ljsw825", "ljsw850", "ljsw875", "ljsw900"]


def jsw_row(sid, side, visit="V00", readprj="16", mcmjsw=4.0, impixsz=0.15, barcode=1001, **flags):
    r = {"src_subject_id": sid, "side": side, "visit": visit, "readprj": readprj, "mcmjsw": mcmjsw,
         "impixsz": impixsz, "barcode": barcode, "mjswbb": 0, "nommjsw": 0, "nomjswx": 0, "noljswx": 0,
         "incplm": 0, "incpll": 0}
    r.update({c: 5.0 for c in MED + LAT})
    r.update(flags)
    return r


def crop_row(sid, side, usable=True, spacing=0.15, acc=1001):
    k = "R" if side == 1 else "L"
    return {"knee_id": f"{sid}_{k}", "src_subject_id": sid, "side": side, "knee": k,
            "crop_file": f"data/processed/knee_crops_v00/{sid}_{k}.png", "crop_usable": usable,
            "native_spacing_mm": spacing, "accession_number": acc}


@pytest.fixture
def splits():
    return pd.DataFrame({"src_subject_id": [1, 2, 3, 4], "split": ["train", "train", "val", "test"]})


def test_targets_order():
    assert TARGETS == ["mcmjsw"] + MED + LAT


def test_oriented_crop_puts_medial_right(tmp_path):
    a = np.zeros((3, 3), np.uint16)
    a[:, 0] = 1000
    p = str(tmp_path / "c.png")
    cv2.imwrite(p, a)
    assert oriented_crop(p, "L")[:, 2].tolist() == [1000, 1000, 1000]
    assert oriented_crop(p, "R")[:, 0].tolist() == [1000, 1000, 1000]
    assert oriented_crop(p, "R").dtype == np.float32


def test_labels_keep_bone_on_bone_and_mask_unmeasurable(splits):
    jsw = pd.DataFrame([jsw_row(1, 1, mcmjsw=0.0, mjswbb=1), jsw_row(1, 2, nommjsw=1, mcmjsw=np.nan)])
    crops = pd.DataFrame([crop_row(1, 1), crop_row(1, 2)])
    lab = build_jsw_labels(jsw, crops, splits).set_index("knee_id")
    assert lab.loc["1_R", "mcmjsw"] == 0.0 and lab.loc["1_R", "mask_mcmjsw"] == 1
    assert lab.loc["1_L", "mask_mcmjsw"] == 0


def test_profile_masks_follow_flags(splits):
    jsw = pd.DataFrame([jsw_row(2, 1, nomjswx=1), jsw_row(2, 2, noljswx=1, ljsw900=np.nan)])
    crops = pd.DataFrame([crop_row(2, 1), crop_row(2, 2)])
    lab = build_jsw_labels(jsw, crops, splits).set_index("knee_id")
    assert (lab.loc["2_R", [f"mask_{c}" for c in MED]] == 0).all()
    assert (lab.loc["2_R", [f"mask_{c}" for c in LAT]] == 1).all()
    assert (lab.loc["2_L", [f"mask_{c}" for c in LAT]] == 0).all()


def test_labels_only_v00_proj16_usable(splits):
    jsw = pd.DataFrame([jsw_row(3, 1), jsw_row(3, 1, visit="V01"), jsw_row(3, 2, readprj="20A"),
                        jsw_row(4, 1), jsw_row(4, 2, barcode=999)])
    crops = pd.DataFrame([crop_row(3, 1), crop_row(3, 2), crop_row(4, 1, usable=False), crop_row(4, 2)])
    lab = build_jsw_labels(jsw, crops, splits)
    assert lab.knee_id.tolist() == ["3_R"]
    assert lab.split.tolist() == ["val"]


def test_targets_scaled_by_factor(splits):
    jsw = pd.DataFrame([jsw_row(1, 1, impixsz=0.15, mcmjsw=4.0)])
    crops = pd.DataFrame([crop_row(1, 1, spacing=0.165)])
    lab = build_jsw_labels(jsw, crops, splits).iloc[0]
    assert lab.scale_factor == pytest.approx(1.1)
    assert lab.raw_mcmjsw == 4.0 and lab.mcmjsw == pytest.approx(4.4)


def test_scale_ratio_is_computed(splits):
    jsw = pd.DataFrame([jsw_row(1, 1, impixsz=0.15), jsw_row(2, 1, impixsz=0.165, barcode=1001)])
    crops = pd.DataFrame([crop_row(1, 1, spacing=0.15), crop_row(2, 1, spacing=0.15)])
    r = scale_check(build_jsw_labels(jsw, crops, splits))
    assert r["n"] == 2 and r["median_ratio"] == pytest.approx(1.05)
