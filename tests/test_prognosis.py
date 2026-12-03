"""Part 2 cohort and feature-set rules, on small hand-written tables (code check only, never results)."""
import numpy as np
import pandas as pd

from kneeoa.jsw_labels import TARGETS
from kneeoa.prognosis import EVENT_MM, build_cohort, feature_sets, g_features

FD = "data/processed/feature_dictionary.csv"


def labels():
    return pd.DataFrame({"knee_id": ["1_R", "1_L", "2_R", "3_R", "4_R"], "src_subject_id": [1, 1, 2, 3, 4],
                         "side": [1, 2, 1, 1, 1], "split": ["train", "train", "val", "test", "train"],
                         "raw_mcmjsw": [4.0, 0.0, 3.0, 5.0, 4.0], "mjswbb": [0, 1, 0, 0, 0], "nommjsw": [0, 0, 0, 0, 0]})


def jsw_raw():
    return pd.DataFrame({"src_subject_id": [1, 1, 2, 3, 4], "side": [1, 2, 1, 1, 1], "visit": ["V06"] * 4 + ["V05"],
                         "readprj": ["16"] * 5, "mcmjsw": [3.3, 0.0, 2.4, 4.9, 1.0], "nommjsw": [0] * 5})


def test_cohort_rules():
    c = build_cohort(labels(), jsw_raw()).set_index("knee_id")
    assert set(c.index) == {"1_R", "2_R", "3_R"}         # 1_L: mJSW 0 / bone-on-bone; 4_R: no V06 read
    assert EVENT_MM == -0.7
    assert bool(c.loc["1_R", "event"]) is True           # 3.3 - 4.0 = -0.7 -> event (<= -0.7)
    assert bool(c.loc["2_R", "event"]) is False          # -0.6
    assert bool(c.loc["3_R", "event"]) is False
    assert np.isclose(c.loc["2_R", "delta_mm"], -0.6)


def test_feature_sets_exclude_followup_and_target():
    cols = pd.read_csv(FD).column.tolist() + ["mjsw48", "delta_mm", "event", "mjsw0", "g_mcmjsw", "g_pc1"]
    sets = feature_sets(cols, FD)
    banned = {"mjsw48", "delta_mm", "event", "mjsw0"}
    for name, s in sets.items():
        assert not banned & set(s), name
        assert not any("v06" in c.lower() or "48" in c for c in s), name


def test_feature_sets_nested():
    cols = pd.read_csv(FD).column.tolist() + ["g_mcmjsw", "g_lateral_min_pred", "g_pc1"]
    s = {k: set(v) for k, v in feature_sets(cols, FD).items()}
    assert s["A"] < s["B"] and s["A"] < s["A+G"] and s["B"] < s["B+G"]
    assert s["A+G"] - s["A"] == s["B+G"] - s["B"] == {"g_mcmjsw", "g_lateral_min_pred", "g_pc1"}
    assert len(s["A"]) == 25                              # 23 clinical + age + sex


def test_g_features_train_rows_come_from_folds():
    cohort = pd.DataFrame({"knee_id": ["a", "b", "c"], "split": ["train", "train", "val"]})
    rows = []
    for k, src, v in [("a", "full", 1.0), ("a", "fold2", 2.0), ("b", "fold0", 3.0), ("c", "full", 4.0), ("c", "fold1", 9.0)]:
        rows.append({"knee_id": k, "source": src, **{t: v for t in TARGETS}, "lateral_min_pred": v})
    preds = pd.DataFrame(rows)
    rng = np.random.default_rng(0)
    embed = {"knee_id": preds.knee_id.values, "source": preds.source.values, "embed": rng.normal(size=(5, 512))}
    g = g_features(cohort, preds, embed, n_pca=2).set_index("knee_id")
    assert g.loc["a", "g_mcmjsw"] == 2.0 and g.loc["b", "g_mcmjsw"] == 3.0 and g.loc["c", "g_mcmjsw"] == 4.0
    assert g.loc["a", "g_source"].startswith("fold") and g.loc["c", "g_source"] == "full"
    assert {"g_pc1", "g_pc2"} <= set(g.columns)
