"""The paper's JSN percentage, JSN class, intercondylar osteophytes (Algorithm 6) and KL rule table (Table 4),
on small hand-written inputs (code checks only, no results)."""
import numpy as np
import pandas as pd
import pytest

from kneeoa.traditional.kl import intercondylar_osteophytes, interpret_kl, jsn_class, jsn_percent, kl_from_rules


def test_jsn_percent_follows_equation_2():
    p = jsn_percent(np.array([5.0, 3.0, 2.0, -1.0, np.nan]), jsw_min=4.0, jsw_avg=5.0)
    assert p[:4].tolist() == pytest.approx([0.0, 20.0, 40.0, 100.0]) and np.isnan(p[4])


def test_jsn_class_bands():
    assert jsn_class(np.array([0.0, 10.0, 25.0, 50.0, 60.0, 75.0, 80.0])).tolist() == [0, 1, 2, 2, 3, 3, 4]


def test_kl_rule_table_steps_down_when_osteophytes_are_missing():
    kl = kl_from_rules(np.array([10.0, 30.0, 30.0, 60.0, 60.0, 80.0, 100.0, np.nan]), np.array([0, 0, 1, 1, 2, 2, 0, 3]))
    assert kl[:7].tolist() == [1, 1, 2, 2, 3, 4, 4] and np.isnan(kl[7])


def test_sharp_high_peak_is_an_osteophyte_and_a_gentle_bump_is_not():
    cols = np.arange(30)
    sharp = np.full(30, 100.0)
    sharp[13:18] = [96, 92, 88, 92, 96]                         # 12 px high, slope 4 on both sides
    gentle = 100.0 - 4 * np.exp(-((cols - 15) / 6.0) ** 2)      # 4 px high, slope < 1
    regions = [(0, 0)] * 3 + [(0, 15), (15, 30)] + [(30, 30)] * 3
    for y, n in ((sharp, 1), (gentle, 0)):
        trace = pd.DataFrame({"col": cols, "femur_y": 50.0, "tibia_y": y, "interpolated": False})
        assert intercondylar_osteophytes(trace, regions, gap_px=24.0) == n


def test_interpret_kl_covers_three_cases():
    assert interpret_kl(0.01, 0.1) == "CNN tabanlı KL derecelemesi, makalenin kural tabanlı derecelemesinden daha doğru."
    assert interpret_kl(-0.01, 0.1) == "Bu veride CNN tabanlı KL derecelemesinin daha doğru olduğu gösterilemedi."
    assert interpret_kl(-0.1, -0.01).endswith("; makalenin derecelemesi anlamlı ölçüde daha doğru.")
