"""Pain-link (ağrı) functions on small hand-written frames (code checks only, no results)."""
import numpy as np
import pandas as pd

from kneeoa.agri import assoc, assoc_diff, interpret_pain, knee_pain, within_person


def test_knee_pain_maps_side_1_to_right_and_2_to_left():
    w = pd.DataFrame({"src_subject_id": [7, 7], "visit": ["V00", "V06"],
                      "womac_pain_right": [3, 5], "womac_pain_left": [1, np.nan]})
    p = knee_pain(w, "V00", "pain0").sort_values("side")
    assert p.side.tolist() == [1, 2] and p.pain0.tolist() == [3.0, 1.0]


def test_assoc_is_positive_when_narrowing_goes_with_more_pain():
    assert assoc(pd.Series([-1.0, -0.5, 0.0, np.nan]), pd.Series([3.0, 2.0, 0.0, 9.0])) == 1.0


def test_assoc_diff_uses_complete_rows_and_patients():
    df = pd.DataFrame({"a": [-1.0, -0.6, -0.2, 0.0, -0.8, -0.1], "b": [0.0, -1.0, 0.0, -1.0, 0.0, -1.0],
                       "pain": [5.0, 3.0, 1.0, 0.0, 4.0, np.nan], "g": [1, 1, 2, 2, 3, 3]})
    r = assoc_diff(df, "a", "b", "pain", "g", n_boot=200)
    assert r["n"] == 5 and r["diff"] > 0 and r["lo"] <= r["diff"] <= r["hi"]


def test_within_person_compares_the_two_knees_of_a_patient():
    df = pd.DataFrame({"src_subject_id": [1, 1, 2, 2, 3, 3, 4], "side": [1, 2, 1, 2, 1, 2, 1],
                       "d": [-1.0, 0.0, 0.0, -0.5, -0.2, -0.1, -3.0], "dp": [4.0, 0.0, 0.0, 2.0, 1.0, 0.0, 9.0]})
    r = within_person(df, "d", "dp")
    assert r["n_patients"] == 3 and r["r"] == 1.0


def test_interpret_pain_covers_three_cases():
    assert interpret_pain(0.01, 0.1).startswith("CNN'in ölçtüğü daralma, ağrıdaki kötüleşmeyle")
    assert interpret_pain(-0.01, 0.1) == "Bu veride CNN'in ölçtüğü daralmanın ağrıyla daha güçlü ilişkili olduğu gösterilemedi."
    assert interpret_pain(-0.1, -0.01).endswith("anlamlı ölçüde daha güçlü ilişkili.")
