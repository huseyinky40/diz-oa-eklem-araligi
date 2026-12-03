"""Leave-one-site-out (merkez dışı) helpers on small hand-written frames (code checks only, no results)."""
import pandas as pd
import pytest

from kneeoa.loco import interpret_loco, loco_did


def test_interpret_loco_uses_the_margin():
    assert interpret_loco(0.00, 0.04).startswith("CNN, eğitimde hiç görmediği merkezlerde de neredeyse aynı doğrulukta")
    assert interpret_loco(0.06, 0.09).startswith("CNN, eğitimde görmediği merkezlerde anlamlı ölçüde daha kötü")
    assert interpret_loco(0.01, 0.07) == "Bu veride CNN'in görmediği merkezlerdeki kaybının 0,05 mm'den az olduğu gösterilemedi."


def test_did_removes_the_loss_shared_by_seen_and_unseen_rows():
    df = pd.DataFrame({"e_full": [0.2] * 6, "e_loco": [0.35, 0.25, 0.25, 0.30, 0.20, 0.20],
                       "unseen": [True, False, False, True, False, False], "group": [1, 1, 1, 2, 2, 2]})
    r = loco_did(df, n_boot=200)
    assert r["diff"] == pytest.approx(0.1) and r["lo"] <= r["diff"] <= r["hi"]
