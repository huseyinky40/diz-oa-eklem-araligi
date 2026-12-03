"""Uncertainty (güvensizlik) score functions on small hand-written arrays (code checks only, no results)."""
import numpy as np
import pytest

from kneeoa.reliability import (capture, flag_threshold, flagged_mae_diff, interpret_change_reliability,
                                interpret_reliability, risk_coverage, spread)


def test_spread_is_the_row_sd_of_the_models():
    u = spread(np.array([[1.0] * 6, [0, 2, 0, 2, 0, 2], [1, 2, 3, 4, 5, np.nan]]))
    assert u[0] == 0 and u[1] == pytest.approx(np.sqrt(6 / 5)) and np.isnan(u[2])


def test_threshold_is_the_val_quantile():
    assert flag_threshold(np.arange(1.0, 101.0)) == pytest.approx(95.05)
    assert flag_threshold(np.array([1.0, np.nan, 3.0]), q=0.5) == pytest.approx(2.0)


def test_flagged_mae_diff_resamples_patients():
    e = np.array([1.0, 1.0, 0.1, 0.1, 0.1, 0.1])
    flagged = np.array([True, True, False, False, False, False])
    r = flagged_mae_diff(e, flagged, groups=np.array([1, 1, 2, 2, 3, 3]), n_boot=200)
    assert r["diff"] == pytest.approx(0.9) and r["n_flagged"] == 2 and r["n_unflagged"] == 4
    assert r["lo"] <= r["diff"] <= r["hi"]


def test_risk_coverage_refers_the_most_uncertain_first():
    rc = risk_coverage(np.array([0.1, 0.2, 0.9]), np.array([0.1, 0.1, 1.0]), [0.0, 1 / 3])
    assert rc.n_kept.tolist() == [3, 2] and rc.mae_kept.tolist() == pytest.approx([0.4, 0.1])


def test_capture_counts_big_errors_among_the_most_uncertain():
    c = capture(np.array([0.9, 0.8, 0.1, 0.2]), np.array([1.2, 0.1, 0.6, 0.05]), [0.25, 0.5, 1.0], cut=0.5)
    assert c.n_referred.tolist() == [1, 2, 4] and c.n_big.tolist() == [2, 2, 2]
    assert c.caught.tolist() == [1, 1, 2] and c.by_chance.tolist() == pytest.approx([0.5, 1.0, 2.0])


def test_wording_covers_three_cases():
    assert interpret_reliability(0.1, 0.3) == "Güvensizlik skoru, CNN'in hatalı ölçümlerini ayırt ediyor."
    assert interpret_reliability(-0.1, 0.2) == "Bu veride güvensizlik skorunun hatalı ölçümleri ayırt ettiği gösterilemedi."
    assert interpret_reliability(-0.3, -0.1).endswith("işaretli dizlerin hatası anlamlı ölçüde daha küçük.")


def test_change_wording_covers_three_cases():
    assert interpret_change_reliability(0.1, 0.3) == "Değişim güvensizlik skoru, CNN'in hatalı değişim ölçümlerini ayırt ediyor."
    assert interpret_change_reliability(-0.1, 0.2) == ("Bu veride değişim güvensizlik skorunun hatalı değişim ölçümlerini "
                                                       "ayırt ettiği gösterilemedi.")
    assert interpret_change_reliability(-0.3, -0.1).endswith("; işaretli dizlerin değişim hatası anlamlı ölçüde daha küçük.")
