"""Part 1 evaluation must look at the test split only (hand-written toy tables; code check only)."""
import numpy as np
import pandas as pd

from kneeoa.jsw_labels import TARGETS
from kneeoa.part1_eval import evaluate_part1


def toy(split, n, seed):
    rng = np.random.default_rng(seed)
    ids = [f"{split}{i}" for i in range(n)]
    lab = pd.DataFrame({"knee_id": ids, "src_subject_id": [f"{split}s{i // 2}" for i in range(n)], "split": split,
                        "xrkl": rng.integers(0, 5, n), "mjswbb": 0})
    for t in TARGETS:
        lab[t] = rng.uniform(2, 6, n)
        lab[f"mask_{t}"] = 1
    cnn = pd.DataFrame({"knee_id": ids, "split": split, "source": "full",
                        **{t: lab[t] + rng.normal(0, 0.3, n) for t in TARGETS}})
    cnn["lateral_min_pred"] = cnn[[t for t in TARGETS if t.startswith("ljsw")]].min(axis=1)
    trad = pd.DataFrame({"knee_id": ids, "split": split, "medial_min_mm": lab.mcmjsw - 1 + rng.normal(0, 0.5, n),
                         "lateral_min_mm": rng.uniform(2, 6, n)})
    img = pd.DataFrame({"knee_id": ids, "manufacturer": "Swissray", "modality": "CR"})
    return lab, cnn, trad, img


def test_evaluate_part1_uses_only_test_split():
    test = toy("test", 12, 0)
    other = toy("val", 8, 1)
    a = evaluate_part1(*test, n_boot=50)
    b = evaluate_part1(*(pd.concat([x, y], ignore_index=True) for x, y in zip(test, other)), n_boot=50)
    pd.testing.assert_frame_equal(a["main"], b["main"])
    pd.testing.assert_frame_equal(a["subgroups"], b["subgroups"])
    assert a["bootstrap"] == b["bootstrap"]
    assert a["main"].n.max() == 12


def test_report_limitations_cover_the_review_points():
    """The Part 1 report states how far the result reaches (independent review, Important 2 and 3)."""
    from kneeoa.part1_eval import LIMITATIONS

    text = " ".join(LIMITATIONS)
    for point in ["uyum", "eğitimsiz", "yeniden uygulama", "Algoritma 3", "sabit sapma", "JSN", "OAI içi", "val",
                  "part1_traditional_alg3_ek.md"]:                 # the post-hoc test with the rule (2026-11-01)
        assert point in text, point
