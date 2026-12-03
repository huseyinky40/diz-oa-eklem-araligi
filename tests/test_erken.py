"""Early-progression (erken ilerleme) functions on small hand-written frames (code checks only, no results)."""
import numpy as np
import pandas as pd
import pytest

from kneeoa.erken import add_changes, add_outcomes, expert_reading, interpret_early, prediction_set


def test_event_boundary_is_inclusive():
    d = add_outcomes(pd.DataFrame({"mjsw12": [4.7, 4.6], "mjsw24": [4.5, 4.5], "mjsw48": [4.0, 4.0]}))
    assert d.d12_48.tolist() == [-0.7, -0.6] and d.event_12_48.tolist() == [True, False]


def test_missing_reading_is_not_a_non_event():
    d = add_outcomes(pd.DataFrame({"mjsw12": [np.nan], "mjsw24": [4.5], "mjsw48": [4.0]}))
    assert d.event_12_48.isna().all() and d.event_24_48.tolist() == [False]


def test_change_uses_each_visits_ratio():
    d = add_changes(pd.DataFrame({"cnn0_mcmjsw": [4.0], "impixsz0": [0.1116], "spacing0": [0.1],
                                  "cnn1_mcmjsw": [4.0], "impixsz1": [0.1], "spacing1": [0.1],
                                  "trad0_med_alg3": [np.nan], "trad1_med_alg3": [3.0], "mjsw0": [5.0], "mjsw12": [4.9]}))
    assert d.d12_cnn.iloc[0] == pytest.approx(-0.464) and np.isnan(d.d12_trad.iloc[0])
    assert d.d12_expert.iloc[0] == pytest.approx(-0.1)


def test_prediction_set_needs_cnn_change_and_12m_reading():
    d = pd.DataFrame({"mjsw12": [4.0, np.nan, 4.0], "d12_cnn": [0.1, 0.1, np.nan]})
    assert prediction_set(d).index.tolist() == [0]


def test_expert_reading_keeps_project_16_measurable_rows():
    raw = pd.DataFrame({"src_subject_id": [1, 1, 2, 3], "side": [1, 1, 1, 1], "visit": ["V01"] * 4,
                        "readprj": ["16", "20A", "16", 16], "nommjsw": [np.nan, np.nan, 1, 0],
                        "mcmjsw": [4.1, 9.9, 3.0, 5.0]})
    r = expert_reading(raw, "V01", "mjsw12")
    assert r.src_subject_id.tolist() == [1, 3] and r.mjsw12.tolist() == [4.1, 5.0]


def test_interpret_early_covers_three_cases():
    assert interpret_early(0.01, 0.05).startswith("CNN'in ilk yıl ölçtüğü değişim")
    assert interpret_early(-0.01, 0.02) == "Bu veride CNN'in ilk yıl değişim ölçümünün ek katkısı gösterilemedi."
    assert interpret_early(-0.05, -0.01).endswith("B + ΔC, B'den anlamlı ölçüde kötü.")
