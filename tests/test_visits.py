import pytest

from kneeoa.visits import visit_paths


def test_v00_paths_are_the_historical_ones():
    p = visit_paths("V00")
    assert p["crop_table"].endswith("data/processed/knee_crops_v00.csv")
    assert p["crops"].endswith("data/processed/knee_crops_v00")
    assert p["crop_qc"].endswith("reports/crop_qc") and p["side_qc"].endswith("reports/side_qc")
    assert p["verification"].endswith("data/manifests/xray_archive_verification.csv")


def test_v06_never_writes_where_v00_lives():
    a, b = visit_paths("V00"), visit_paths("V06")
    assert all(a[k] != b[k] for k in a)


def test_v01_never_writes_where_v00_or_v06_live():
    v1 = visit_paths("V01")
    assert v1["manifest"].endswith("data/manifests/v01_bpa_knee_manifest.csv")
    for other in ("V00", "V06"):
        o = visit_paths(other)
        assert all(v1[k] != o[k] for k in o)


def test_unknown_visit_raises():
    with pytest.raises(KeyError):
        visit_paths("V03")
