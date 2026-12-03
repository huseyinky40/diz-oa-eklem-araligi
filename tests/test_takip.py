"""Follow-up (takip) analysis functions on small hand-written arrays (code checks only, no results)."""
import numpy as np
import pandas as pd
import pytest

from kneeoa.takip import change_agreement, detection, head_to_head, interpret_primary, model_sources, srm, to_raw


def test_to_raw_uses_each_visits_ratio():
    assert to_raw([4.0], [0.1116], [0.1]).tolist() == pytest.approx([4.464])
    assert to_raw([4.0], [0.2], [0.2]).tolist() == pytest.approx([4.0])


def test_model_sources_follow_v00():
    p = pd.DataFrame({"knee_id": ["a", "b", "c"], "source": ["fold3", "full", "full"]})
    assert model_sources(p, ["a", "b"]).to_dict() == {"a": "fold3", "b": "full"}
    with pytest.raises(ValueError):
        model_sources(p, ["z"])
    with pytest.raises(ValueError):
        model_sources(pd.concat([p, p.head(1)]), ["a"])


def test_change_agreement_and_srm():
    m = change_agreement([0.0, -1.0, -0.5], [0.1, -0.9, -0.5])
    assert m["n"] == 3 and m["mae"] == pytest.approx(0.2 / 3) and m["bias"] == pytest.approx(0.2 / 3)
    assert srm([-1.0, -2.0, -3.0]) == pytest.approx(-2.0)


def test_detection_counts_loss_as_positive_score():
    d = detection([True, False, True, False], [-1.0, 0.1, -0.8, -0.2])
    assert d["auc"] == 1.0 and d["sens"] == 1.0 and d["spec"] == 1.0 and d["n"] == 4


def test_head_to_head_uses_complete_rows_only():
    df = pd.DataFrame({"ref": [0, -1, -1, np.nan], "a": [0, -1, np.nan, 0], "b": [1, 0, -1, 0], "g": [1, 2, 3, 4]})
    assert head_to_head(df, "ref", "a", "b", "g")["n"] == 2


def test_primary_wording_covers_three_cases():
    assert interpret_primary(-0.3, -0.1) == "CNN, eklem boşluğu değişimini geleneksel yöntemden daha doğru ölçüyor."
    assert interpret_primary(-0.1, 0.1) == "Bu veride CNN'in değişim ölçümündeki üstünlüğü gösterilemedi."
    assert interpret_primary(0.1, 0.3).endswith("geleneksel yöntem değişimi anlamlı ölçüde daha doğru ölçüyor.")
