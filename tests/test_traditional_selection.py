"""Configuration choice for the traditional arm, on small hand-made tables (code check only)."""
import numpy as np
import pandas as pd
import pytest

from kneeoa.traditional.selection import select_config


def val_table(spec, n=10):
    """spec: {(fov, px): (n_measured, error_mm)}; truth 3.0 mm for every knee."""
    rows = []
    for (fov, px), (n_meas, err) in spec.items():
        for k in range(n):
            rows.append({"knee_id": f"k{k}", "fov_mm": fov, "out_px": px, "mcmjsw": 3.0,
                         "medial_min_mm": 3.0 + err if k < n_meas else np.nan})
    return pd.DataFrame(rows)


def test_low_coverage_config_cannot_win():
    v = val_table({(140, 224): (1, 0.1), (100, 224): (9, 1.0), (100, 1000): (6, 2.0)})
    chosen, summ = select_config(v, min_coverage=0.5)
    assert chosen == (100, 224)
    assert not summ.set_index(["fov_mm", "out_px"]).loc[(140, 224), "eligible"]


def test_common_set_uses_only_eligible_configs():
    v = val_table({(140, 224): (1, 0.1), (100, 224): (9, 1.0), (100, 1000): (6, 2.0)})
    _, summ = select_config(v, min_coverage=0.5)
    assert (summ.loc[summ.eligible, "n_common"] == 6).all()


def test_no_eligible_config_raises():
    v = val_table({(140, 224): (1, 0.1), (100, 224): (2, 1.0)})
    with pytest.raises(ValueError):
        select_config(v, min_coverage=0.5)
