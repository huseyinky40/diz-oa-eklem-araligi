"""JSW-profile change (profil) functions on small hand-written frames (code checks only, no results)."""
import numpy as np
import pandas as pd
import pytest

from kneeoa.profil import argmin_agreement, expert_profile, interpret_profile, long_form, profile_changes


def test_profile_changes_use_each_visits_ratio():
    df = pd.DataFrame({"e0_a": [5.0], "e6_a": [4.5], "cnn0_a": [4.0], "cnn6_a": [4.0],
                       "impixsz0": [0.1116], "spacing0": [0.1], "impixsz6": [0.1], "spacing6": [0.1]})
    d_exp, d_cnn = profile_changes(df, ["a"])
    assert d_exp.a.iloc[0] == pytest.approx(-0.5) and d_cnn.a.iloc[0] == pytest.approx(-0.464)


def test_uniform_is_the_knees_mean_cnn_change_and_incomplete_knees_drop():
    d_exp = pd.DataFrame({"a": [-1.0, 0.0], "b": [0.0, np.nan]})
    d_cnn = pd.DataFrame({"a": [-0.8, 0.1], "b": [-0.2, 0.1]})
    lf = long_form(d_exp, d_cnn, pd.Series([1, 2]))
    assert lf.knee.tolist() == [0, 0] and lf.ref.tolist() == [-1.0, 0.0]
    assert lf.profile.tolist() == [-0.8, -0.2] and lf.uniform.tolist() == pytest.approx([-0.5, -0.5])
    assert lf.group.tolist() == [1, 1]


def test_argmin_agreement_and_chance():
    d_exp = pd.DataFrame({"a": [-1.0, 0.0], "b": [0.0, 0.0], "c": [0.0, -1.0]})
    d_cnn = pd.DataFrame({"a": [-1.0, 0.0], "b": [0.0, -1.0], "c": [0.0, 0.0]})
    exact, near = argmin_agreement(d_exp, d_cnn, tol=0), argmin_agreement(d_exp, d_cnn, tol=1)
    assert exact["n"] == 2 and exact["rate"] == 0.5 and exact["chance"] == pytest.approx(0.25)
    assert near["rate"] == 1.0 and near["chance"] == pytest.approx(0.75)


def test_expert_profile_keeps_project_16():
    raw = pd.DataFrame({"src_subject_id": [1, 1], "side": [1, 1], "visit": ["V06", "V06"],
                        "readprj": ["20A", 16], "a": [9.9, 4.1]})
    r = expert_profile(raw, "V06", ["a"], "e6_")
    assert r.columns.tolist() == ["src_subject_id", "side", "e6_a"] and r.e6_a.tolist() == [4.1]


def test_interpret_profile_covers_three_cases():
    assert interpret_profile(-0.05, -0.01).startswith("CNN, daralmanın medial eklem boyunca")
    assert interpret_profile(-0.01, 0.02) == "Bu veride CNN'in daralmanın yerini ölçtüğü gösterilemedi."
    assert interpret_profile(0.01, 0.05).endswith("tek bir ortalamadan anlamlı ölçüde kötü.")
