import pandas as pd

from kneeoa.splits import load_splits, subject_folds


def test_subject_folds_deterministic_and_balanced():
    ids = list(range(1000, 1103))
    a = subject_folds(ids, k=5, seed=2026)
    b = subject_folds(list(reversed(ids)), k=5, seed=2026)
    assert a == b
    sizes = pd.Series(a).value_counts()
    assert set(a.values()) == {0, 1, 2, 3, 4}
    assert sizes.max() - sizes.min() <= 1


def test_subject_folds_keep_knees_together():
    knees = pd.DataFrame({"src_subject_id": [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6], "side": [1, 2] * 5 + [1]})
    folds = subject_folds(knees.src_subject_id.unique(), k=5)
    knees["fold"] = knees.src_subject_id.map(folds)
    assert knees.groupby("src_subject_id").fold.nunique().max() == 1


def test_load_splits_has_three_splits():
    s = load_splits()
    assert set(s.split) == {"train", "val", "test"}
    assert s.src_subject_id.is_unique
