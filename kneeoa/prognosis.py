"""Part 2: 4-year (OAI V06, ~48 months) medial minimum JSW loss.

Cohort: knees with a usable baseline crop and OAI project-16 `mcmjsw` at V00 and V06. Both values are
raw OAI readings (same scale), so delta_mm = mjsw48 - mjsw0 is a change between two expert readings.
Feature sets (all from baseline only):
  A   = clinical (23 `clinical_feature` columns of the feature dictionary) + age + sex
  B   = A + expert baseline radiograph readings (mJSW, JSW profiles, KL, OARSI JSN/osteophyte, FTA, BMA)
  A+G, B+G = the same plus image features G (CNN mm predictions + embedding PCA), prefixed `g_`.
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from kneeoa.jsw_labels import LATERAL, MEDIAL, TARGETS
from kneeoa.metrics import auc, mae

EVENT_MM = -0.7
CATEGORICAL = ["sex", "race", "ethnicity", "site", "e_cohort"]
SEED = 2026
OARSI = ["xrjsm", "xrjsl", "xrostm", "xrostl", "xrosfm", "xrosfl"]
EXPERT = ["mcmjsw"] + MEDIAL + LATERAL + ["xrkl"] + OARSI + ["ftangle", "bmang"]
G_PREFIX = "g_"
# Report text; the numbers come from scripts/18_review_sensitivity_val.py (independent review, 2026-10-31).
LIMITATIONS = [
    "G'nin gömme bileşenleri train dizlerinde 5 ayrı kat modelinden, val/test dizlerinde tam modelden geliyor. "
    "Ayrı eğitilmiş ağların iç temsilleri aynı uzayda değil: train'de 10 bileşen, dizin hangi kat modelinden "
    "geldiğini %92 doğrulukla ele veriyor ve bazı bileşenlerin JSW ile ilişkisi kat modeline göre işaret "
    "değiştiriyor. mm tahminlerinde de kat modeline özgü kayma var (ortalama −0,13 … +0,02 mm; tam model +0,00). "
    "Modeller G'yi bu tutarsız hâliyle öğrendi; bu, G'nin katkısını küçük gösterme yönünde etki eder. Val'de G "
    "yalnızca 18 mm sütunuyla kurulduğunda da B+G − B farkı sıfır çıktı: ΔAUC −0,000 [−0,007; 0,006] "
    "(`reports/review_sensitivity_val.md`).",
    "B'deki baseline uzman okumaları büyük olasılıkla diğer ziyaretlerin filmleriyle birlikte yapıldı. V00 "
    "kaydındaki `incstps` alanı (\"bir veya daha fazla ziyarette tutarsız konumlama\") ziyaretler arası bir "
    "karşılaştırmadır ve dizlerin %45'inde 1. Bu, B'nin lehine olabilir ve \"yalnızca baseline bilgisi\" "
    "varsayımını zayıflatır. `incstps` = 1 olan dizlerde olay oranı daha yüksek (train+val: 0,28'e karşı 0,23); "
    "ölçülen değişimin bir kısmı konumlama farkı olabilir. OAI okuma belgelerinden ayrıca doğrulanmalı.",
    "Piksel boyutu (`impixsz`) V00 ile V06 arasında A, B, C ve E merkezlerinde neredeyse bütün dizlerde, D "
    "merkezinde ise %37'sinde değişti; bu, cihaz ya da dijitalleştirme değişimine işaret ediyor. En küçük "
    "ortalama kayıp D'de (−0,28 mm; diğer merkezler −0,38 … −0,51 mm). Değişimin bir kısmı cihaz farkı olabilir. "
    "Merkez dört modelin hepsinde özellik olarak yer aldığı için bu etki setler arasında eşit dağılır.",
    "B, baseline `mcmjsw` değerini içeriyor; sonuç da `mjsw48 − mjsw0`. Baseline okumasındaki ölçüm hatası iki "
    "tarafta da yer aldığı için ortalamaya gerileme etkisi var. Bu, önceden belirlenen tasarımın gereği ve B ile "
    "B+G'yi aynı ölçüde etkiliyor.",
    "Değişim iki uzman okuması arasındaki farktır; her okumanın kendi hatası olay tanımını da etkiler.",
    "A+G − A katkısı testte anlamlı (+0,079), ama val'de küçük ve anlamsız: +0,015 [−0,030; 0,058]. Bu yan "
    "bulgu dikkatle yorumlanmalı.",
    "Tüm sonuçlar OAI içi; başka hastane veya cihaz verisiyle dış doğrulama yapılmadı.",
]


def build_cohort(labels: pd.DataFrame, jsw_raw: pd.DataFrame) -> pd.DataFrame:
    """labels: jsw_labels_v00 rows (usable crops); jsw_raw: oai_kxrquantjsw01 (all visits)."""
    base = labels[labels.raw_mcmjsw.notna() & (labels.raw_mcmjsw > 0) & (labels.mjswbb != 1)
                  & (labels.nommjsw.fillna(0) != 1)]
    v6 = jsw_raw[(jsw_raw.visit == "V06") & (jsw_raw.readprj.astype(str) == "16")
                 & (jsw_raw.nommjsw.fillna(0) != 1) & jsw_raw.mcmjsw.notna()]
    v6 = v6[["src_subject_id", "side", "mcmjsw"]].rename(columns={"mcmjsw": "mjsw48"})
    c = base.merge(v6, on=["src_subject_id", "side"], how="inner")
    c = c.assign(mjsw0=c.raw_mcmjsw)
    c["delta_mm"] = (c.mjsw48 - c.mjsw0).round(3)          # OAI readings have 3 decimals
    c["event"] = c.delta_mm <= EVENT_MM
    return c[["knee_id", "src_subject_id", "split", "mjsw0", "mjsw48", "delta_mm", "event"]].reset_index(drop=True)


def _pick_source(df: pd.DataFrame, split: pd.Series) -> pd.Series:
    """Train knees take their out-of-fold row, val/test knees the full model's row."""
    is_train = df.knee_id.map(split) == "train"
    return np.where(is_train, df.source.astype(str).str.startswith("fold"), df.source == "full")


def g_features(cohort: pd.DataFrame, preds: pd.DataFrame, embed, n_pca: int = 10) -> pd.DataFrame:
    split = cohort.set_index("knee_id").split
    p = preds[preds.knee_id.isin(split.index)]
    p = p[_pick_source(p, split)]
    assert not p.knee_id.duplicated().any(), "more than one prediction per knee"
    e = pd.DataFrame({"knee_id": embed["knee_id"], "source": embed["source"]})
    keep = e.knee_id.isin(split.index).to_numpy()
    e, vec = e[keep], np.asarray(embed["embed"])[keep]
    sel = _pick_source(e, split)
    e, vec = e[sel], vec[sel]
    assert not e.knee_id.duplicated().any(), "more than one embedding per knee"
    train = (e.knee_id.map(split) == "train").to_numpy()
    pca = PCA(n_components=n_pca, random_state=2026).fit(vec[train])
    pcs = pd.DataFrame(pca.transform(vec), columns=[f"{G_PREFIX}pc{i + 1}" for i in range(n_pca)])
    pcs.insert(0, "knee_id", e.knee_id.values)
    out = p[["knee_id", "source"] + TARGETS + ["lateral_min_pred"]].rename(
        columns={"source": f"{G_PREFIX}source", **{c: G_PREFIX + c for c in TARGETS + ["lateral_min_pred"]}})
    return cohort[["knee_id"]].merge(out, on="knee_id", how="left").merge(pcs, on="knee_id", how="left")


def feature_sets(columns, feature_dictionary_csv: str) -> dict:
    fd = pd.read_csv(feature_dictionary_csv)
    clinical = fd.loc[fd.role == "clinical_feature", "column"].tolist() + ["age_at_image", "sex"]
    a = list(clinical)
    b = a + EXPERT
    missing = set(b) - set(columns)
    if missing:
        raise KeyError(f"feature columns missing: {sorted(missing)}")
    g = [c for c in columns if c.startswith(G_PREFIX) and c != f"{G_PREFIX}source"]
    return {"A": a, "A+G": a + g, "B": b, "B+G": b + g}


def _as_str(X):
    return pd.DataFrame(X).astype(object).where(pd.DataFrame(X).notna(), "missing").astype(str)


def make_model(kind: str, task: str, columns) -> Pipeline:
    """kind 'linear' (median impute + missing indicator + scaling + Logistic/Ridge) or 'gbm' (HistGB);
    categorical columns one-hot encoded in both."""
    cat = [c for c in columns if c in CATEGORICAL]
    num = [c for c in columns if c not in CATEGORICAL]
    onehot = make_pipeline(FunctionTransformer(_as_str), OneHotEncoder(handle_unknown="ignore", sparse_output=False))
    if kind == "linear":
        numeric = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler())
        est = LogisticRegression(max_iter=5000) if task == "bin" else Ridge()
    else:
        numeric = "passthrough"                              # HistGB handles missing values itself
        est = (HistGradientBoostingClassifier if task == "bin" else HistGradientBoostingRegressor)(random_state=SEED)
    pre = ColumnTransformer([("num", numeric, num), ("cat", onehot, cat)], verbose_feature_names_out=False)
    return Pipeline([("pre", pre), ("est", est)])


def tune(kind: str, task: str, X: pd.DataFrame, y, groups) -> Pipeline:
    """Small fixed grid, GroupKFold(5) by patient inside the rows given (train only); refit on them."""
    if kind == "linear":
        grid = {"est__C" if task == "bin" else "est__alpha": [0.01, 0.1, 1, 10]}
    else:
        grid = {"est__max_depth": [3, None], "est__learning_rate": [0.05, 0.1]}
    scoring = "roc_auc" if task == "bin" else "neg_mean_absolute_error"
    gs = GridSearchCV(make_model(kind, task, X.columns), grid, scoring=scoring, cv=GroupKFold(5))
    return gs.fit(X, y, groups=groups).best_estimator_


def interpret_main(lo: float, hi: float) -> str:
    """Design 8.5 wording for the B+G − B AUC difference CI; a CI entirely below 0 is named explicitly."""
    if lo > 0:
        return "Röntgen, uzman ölçümleri ve klinik bilgilerin ötesinde prognostik bilgi taşıyor."
    if hi < 0:
        return "Bu veride ek bilgi saptanmadı. B+G, B'den anlamlı ölçüde kötü."
    return "Bu veride ek bilgi saptanmadı."


def _score(model, task, X):
    return model.predict_proba(X)[:, 1] if task == "bin" else model.predict(X)


def select_and_predict(feats: pd.DataFrame, y: pd.Series, cols, task: str, tune_fn=tune) -> dict:
    """Tune both kinds on train, pick the better on val (AUC / MAE), predict test once.
    The chosen model is the one fit on train only. Without test rows, test_pred is None."""
    tr, va, te = (feats.split == s for s in ("train", "val", "test"))
    fitted, val_score = {}, {}
    for kind in ("linear", "gbm"):
        fitted[kind] = tune_fn(kind, task, feats.loc[tr, cols], y[tr], feats.loc[tr, "src_subject_id"])
        p = _score(fitted[kind], task, feats.loc[va, cols])
        val_score[kind] = auc(y[va], p) if task == "bin" else mae(y[va], p)
    kind = max(val_score, key=val_score.get) if task == "bin" else min(val_score, key=val_score.get)
    m = fitted[kind]
    return {"kind": kind, "val_score": val_score, "model": m,
            "val_pred": _score(m, task, feats.loc[va, cols]),
            "test_pred": _score(m, task, feats.loc[te, cols]) if te.any() else None}
