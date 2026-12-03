import os

import numpy as np
import pandas as pd
import pytest

from kneeoa.crops import oriented_crop

WEIGHTS = "data/models/dexined/DexiNed_BIPED_10.pth"


@pytest.mark.skipif(not os.path.exists(WEIGHTS), reason="DexiNed weights not downloaded")
def test_dexined_shape_and_range():
    from kneeoa.traditional.dexined import dexined_edges, load_dexined
    crops = pd.read_csv("data/processed/knee_crops_v00.csv")
    r = crops[crops.crop_usable].iloc[0]
    a = oriented_crop(r.crop_file, r.knee)
    lo, hi = np.percentile(a, [1, 99])
    img = (np.clip((a - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)[::4, ::4]
    edges = dexined_edges(load_dexined(WEIGHTS, "cpu"), img)
    assert edges.shape == img.shape and edges.dtype == np.uint8
    assert (edges < 255).any() and (edges > 0).any()
    assert np.median(edges) > 200  # white background with dark thin edges
