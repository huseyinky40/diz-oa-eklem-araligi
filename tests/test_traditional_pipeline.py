import os

import numpy as np
import pytest

from kneeoa.traditional.pipeline import clahe, locate_roi, template_box


def test_clahe_keeps_shape_and_dtype():
    img = (np.arange(64 * 64) % 256).reshape(64, 64).astype(np.uint8)
    out = clahe(img)
    assert out.shape == img.shape and out.dtype == np.uint8


def test_locate_roi_finds_pattern():
    rng = np.random.default_rng(0)
    img = np.zeros((100, 100), np.uint8)
    patch = rng.integers(0, 255, (10, 20)).astype(np.uint8)
    img[50:60, 40:60] = patch
    assert locate_roi(img, patch) == (40, 50, 60, 60)


def test_template_box_is_centred_and_sized_in_mm():
    x0, y0, x1, y1 = template_box(out_px=1000, w_mm=24, h_mm=30)
    assert (x1 - x0, y1 - y0) == (171, 214)
    assert abs((x0 + x1) / 2 - 500) <= 1 and abs((y0 + y1) / 2 - 500) <= 1


def test_template_box_respects_field_of_view():
    x0, y0, x1, y1 = template_box(out_px=224, w_mm=24, h_mm=30, fov_mm=100)
    assert (x1 - x0, y1 - y0) == (54, 67)


def test_fov_window_is_centred_in_crop_pixels():
    from kneeoa.traditional.pipeline import fov_window
    assert fov_window(1000, fov_mm=100) == (143, 857)
    assert fov_window(1000, fov_mm=140) == (0, 1000)


LABELS = "data/processed/jsw_labels_v00.csv"


def labels_with_kl():
    import pandas as pd

    lab = pd.read_csv(LABELS)
    kl = pd.read_csv("data/processed/knee_labels_v00.csv")[["knee_id", "xrkl"]]
    return lab[lab.mask_mcmjsw == 1].merge(kl, on="knee_id", how="left")


@pytest.mark.skipif(not os.path.exists(LABELS), reason="needs processed labels")
def test_reference_matches_part1():
    from kneeoa.traditional.pipeline import reference_from_train

    gap, tpl = reference_from_train(labels_with_kl())
    assert gap == pytest.approx(4.614, abs=1e-3) and tpl.dtype == np.uint8   # logs/13_traditional_jsw_v2.log
