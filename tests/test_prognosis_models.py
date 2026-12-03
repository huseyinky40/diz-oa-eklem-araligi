"""Part 2 model workflow: tuning sees train rows only; models build for both kinds and tasks (toy data)."""
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier

from kneeoa.prognosis import make_model, select_and_predict


def toy(n=60, seed=0):
    rng = np.random.default_rng(seed)
    f = pd.DataFrame({"knee_id": [f"k{i}" for i in range(n)], "src_subject_id": [i // 2 for i in range(n)],
                      "split": ["train"] * 40 + ["val"] * 10 + ["test"] * 10,
                      "bmi": rng.normal(28, 4, n), "sex": rng.choice(["1", "2"], n), "race": rng.choice([1, 2, np.nan], n)})
    f.loc[3, "bmi"] = np.nan
    y = pd.Series(rng.integers(0, 2, n).astype(bool), index=f.index)
    return f, y


def test_tune_never_sees_val_or_test():
    f, y = toy()
    seen = []

    def recording_tune(kind, task, X, yy, groups):
        seen.append(set(f.loc[X.index, "split"]))
        return DummyClassifier(strategy="prior").fit(X, yy)

    out = select_and_predict(f, y, ["bmi", "sex", "race"], "bin", tune_fn=recording_tune)
    assert seen and all(s == {"train"} for s in seen)
    assert len(out["test_pred"]) == 10 and out["kind"] in ("linear", "gbm")


def test_make_model_fits_with_missing_and_categorical_values():
    f, y = toy()
    X = f[["bmi", "sex", "race"]]
    for kind in ("linear", "gbm"):
        assert make_model(kind, "bin", X.columns).fit(X, y).predict_proba(X).shape == (60, 2)
        assert make_model(kind, "reg", X.columns).fit(X, f.bmi.fillna(28)).predict(X).shape == (60,)


def test_main_question_wording_covers_all_three_cases():
    from kneeoa.prognosis import interpret_main

    assert interpret_main(0.01, 0.05) == "Röntgen, uzman ölçümleri ve klinik bilgilerin ötesinde prognostik bilgi taşıyor."
    assert interpret_main(-0.02, 0.03) == "Bu veride ek bilgi saptanmadı."
    worse = interpret_main(-0.05, -0.01)
    assert worse.startswith("Bu veride ek bilgi saptanmadı.") and "kötü" in worse


def test_select_and_predict_runs_without_test_rows():
    """Val-only sensitivity analyses must not need (or touch) the test split."""
    f, y = toy()
    keep = f.split != "test"
    out = select_and_predict(f[keep], y[keep], ["bmi", "sex", "race"], "bin")
    assert out["test_pred"] is None and len(out["val_pred"]) == 10


def test_report_limitations_cover_the_review_points():
    """The Part 2 report names the G feature-space mismatch and the reading/device caveats (review Important 1, 4)."""
    from kneeoa.prognosis import LIMITATIONS

    text = " ".join(LIMITATIONS)
    for point in ["kat modeli", "aynı uzayda", "incstps", "impixsz", "ortalamaya gerileme", "OAI içi"]:
        assert point in text, point
