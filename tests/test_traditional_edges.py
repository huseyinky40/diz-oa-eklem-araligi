"""Unit tests for the paper's edge tracing (Algorithms 1-4) on small hand-drawn binary arrays.

These arrays only check the code's geometry; they are never used for training or results.
"""
import numpy as np
import pandas as pd
import pytest

from kneeoa.traditional.edges import binarize, compartment_minima, region_bounds, trace_femur_tibia

W, H = 120, 60
ROI = (50, 5, 70, 55)  # x0, y0, x1, y1: intercondylar region


def two_lines(femur_y=20, tibia_y=30):
    e = np.zeros((H, W), bool)
    e[femur_y, :] = True
    e[tibia_y, :] = True
    return e


def test_binarize_dark_edges():
    assert binarize(np.array([[0, 99, 100, 255]], np.uint8)).tolist() == [[True, True, False, False]]


def test_region_bounds_follow_algorithm_1():
    r = region_bounds(W, ROI)
    assert len(r) == 8
    assert r[0][0] == 15 and r[2][1] == 50          # r1..r3 from w/8 to the ROI's left edge
    assert r[3] == (50, 60) and r[4] == (60, 70)      # ROI split in two at its middle
    assert r[5][0] == 70 and r[7][1] == 105           # r6..r8 from the ROI's right edge to 7w/8


def test_trace_two_parallel_lines_gives_constant_gap():
    t = trace_femur_tibia(two_lines(), ROI, gap_benchmark_px=10)
    assert len(t) > 60
    assert ((t.tibia_y - t.femur_y) == 10).all()


def test_trace_interpolates_missing_femur_segment():
    e = two_lines()
    e[20, 28:33] = False                             # 5-column gap inside r2 (26..38)
    t = trace_femur_tibia(e, ROI, gap_benchmark_px=10).set_index("col")
    assert t.loc[28:32, "interpolated"].all()
    assert (t.loc[28:32, "femur_y"] == 20).all()
    assert not t.loc[20:27, "interpolated"].any()


def test_trace_rejects_sporadic_noise():
    e = two_lines()
    e[25, 40:42] = True                              # isolated 2-pixel speck between the lines
    t = trace_femur_tibia(e, ROI, gap_benchmark_px=10)
    assert ((t.tibia_y - t.femur_y) == 10).all()


def test_compartment_minima_uses_medial_right():
    regions = region_bounds(W, ROI)
    cols = list(range(15, 50)) + list(range(70, 105))
    gap = [9] * 35 + [6] * 35
    trace = pd.DataFrame({"col": cols, "femur_y": 20, "tibia_y": [20 + g for g in gap], "interpolated": False})
    m = compartment_minima(trace, regions, mm_per_px=0.5)
    assert m["medial_min_mm"] == pytest.approx(3.0)
    assert m["lateral_min_mm"] == pytest.approx(4.5)


def test_trace_keeps_narrow_joint_of_two_rows():
    e = two_lines(20, 22)                            # narrowed joint: edges 2 rows apart
    e[22, 30:33] = False                             # tibia edge briefly missing inside r2
    t = trace_femur_tibia(e, ROI, gap_benchmark_px=10)
    assert len(t) > 60
    assert ((t.tibia_y - t.femur_y) == 2).all()


def merged(c0, c1):
    """Femur (row 20) and tibia (row 26) fuse into one edge at row 25 over columns c0..c1-1."""
    e = two_lines(20, 26)
    e[20, c0:c1] = False
    e[26, c0:c1] = False
    e[25, c0:c1] = True
    return e


def test_missing_femur_is_never_predicted_on_the_tibia_edge():
    t = trace_femur_tibia(merged(20, 25), ROI, gap_benchmark_px=10).set_index("col")
    assert ((t.tibia_y - t.femur_y) >= 2).all()
    assert (t.loc[20:24, "femur_y"] == 20).all() and t.loc[20:24, "interpolated"].all()


def test_trace_restarts_after_an_unresolved_stretch():
    t = trace_femur_tibia(merged(22, 31), ROI, gap_benchmark_px=10)    # fused across the r1/r2 border
    assert ((t.tibia_y - t.femur_y) >= 2).all()
    assert not t.col.between(22, 30).any()
    assert t.col.between(31, 59).sum() == 29


def test_initial_edges_skip_short_segments():
    e = two_lines()
    e[:, 15:18] = False                              # real edges start at col 18 ...
    e[8, 15:17] = True                               # ... a 2-column speck pair sits at the outer edge
    e[12, 15:17] = True
    t = trace_femur_tibia(e, ROI, gap_benchmark_px=10)
    assert t.col.min() >= 18
    assert ((t.tibia_y - t.femur_y) == 10).all()


def test_start_pair_must_span_half_a_region():
    e = two_lines()
    e[:, 15:21] = False                              # r1 is 12 columns wide: a start needs >= 6 columns
    e[8, 15:20] = True                               # a 5-column pair at the outer edge is too short
    e[12, 15:20] = True
    t = trace_femur_tibia(e, ROI, gap_benchmark_px=10)
    assert t.col.min() >= 21
    assert ((t.tibia_y - t.femur_y) == 10).all()


def test_predicted_segment_ignores_points_beyond_gap_allowed():
    e = two_lines()
    e[20, 18:23] = False                             # femur missing inside r1 (sloped region)
    e[27, 19:21] = True                              # a fragment 7 rows below it (gap_allowed = 10 / 2 = 5)
    t = trace_femur_tibia(e, ROI, gap_benchmark_px=10).set_index("col")
    assert (t.loc[18:22, "femur_y"] == 20).all()


def test_roi_at_the_image_edge_leaves_that_half_empty():
    t = trace_femur_tibia(two_lines(), (100, 5, 118, 55), gap_benchmark_px=10)   # ROI past 7w/8 = 105
    assert len(t) > 0 and t.col.max() < 109


def double_rim(lower_y):
    """Femur at row 20 and a tibial rim seen as two lines (paper Fig. 6): row 26 and a farther row."""
    e = two_lines(20, 26)
    e[lower_y, :] = True
    return e


def test_farther_tibia_line_takes_over_when_enabled():
    """Paper Algorithm 3, lines 7-10: a valid edge farther from the previous tibia edge becomes the tibia."""
    assert ((trace_femur_tibia(double_rim(30), ROI, gap_benchmark_px=8).pipe(lambda t: t.tibia_y - t.femur_y)) == 6).all()
    t = trace_femur_tibia(double_rim(30), ROI, gap_benchmark_px=8, farther_tibia=True)
    assert len(t) > 60
    assert ((t.tibia_y - t.femur_y) == 10).all()


def test_farther_tibia_line_must_lie_within_the_benchmark_gap():
    t = trace_femur_tibia(double_rim(35), ROI, gap_benchmark_px=8, farther_tibia=True)   # 9 rows below > 8
    assert len(t) > 60
    assert ((t.tibia_y - t.femur_y) == 6).all()
