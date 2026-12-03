"""KL/JSN comparison, evaluation (pre-registered: docs/design/2026-11-02-ek-analizler-tasarim.md, section C).

Written before any KL/JSN result was computed.
  references : train KL 0 knees, expert crop-scale medial mcmjsw and lateral profile minimum; JSW_avg = mean,
               JSW_min = 5th percentile, per compartment
  JSN%       : Eq. 2 per compartment, knee = max(medial, lateral) (medial required); classes as in the paper
  paper KL   : Table 4 on the paper method's JSN% and intercondylar osteophyte count (scripts/31)
  CNN KL     : multinomial logistic regression on the full model's 512-d embedding + 17 mm predictions, trained on
               train KL 1-4, C chosen by val accuracy, test once
  primary    : test, expert KL 1-4, knees the paper method graded: accuracy(CNN) - accuracy(paper),
               patient-level paired bootstrap (2000, seed 2026) -> interpret_kl
  secondary  : JSN-class accuracy and weighted kappa, confusion matrices, per-grade recall, 0-4 CNN classifier,
               coverage, osteophyte counts by KL, Spearman with OARSI medial JSN (xrjsm)

Output: reports/kl_jsn_karsilastirma.md
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import cohen_kappa_score, confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.jsw_labels import LATERAL, TARGETS  # noqa: E402
from kneeoa.metrics import paired_bootstrap  # noqa: E402
from kneeoa.traditional.kl import interpret_kl, jsn_class, jsn_percent, kl_from_rules  # noqa: E402

P = os.path.join(ROOT, "data/processed")
GRID = [0.01, 0.1, 1, 10]


def acc(y, p):
    return float(np.mean(np.asarray(y) == np.asarray(p)))


def fit_kl(X, y, split, grades):
    """Logistic regression on the train knees of the given grades; C by val accuracy on the same grades."""
    tr, va = (split == "train") & np.isin(y, grades), (split == "val") & np.isin(y, grades)
    best = None
    for c in GRID:
        m = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=5000)).fit(X[tr], y[tr])
        a = acc(y[va], m.predict(X[va]))
        if best is None or a > best[0]:
            best = (a, c, m)
    return best


def main():
    k = pd.read_csv(os.path.join(P, "knee_labels_v00.csv"))[["knee_id", "src_subject_id", "xrkl", "xrjsm"]]
    k = k.merge(pd.read_csv(os.path.join(P, "splits_v00.csv"))[["src_subject_id", "split"]], on="src_subject_id")
    z = np.load(os.path.join(P, "kl_cnn_features.npz"))
    f = pd.DataFrame(z["preds"], columns=TARGETS).assign(knee_id=z["knee_id"])
    d = f.merge(k, on="knee_id", validate="1:1")
    X = np.hstack([z["embed"], z["preds"]])[f.knee_id.isin(d.knee_id).to_numpy()]
    lab = pd.read_csv(os.path.join(P, "jsw_labels_v00.csv"))
    lab["exp_lat"] = lab[LATERAL].min(axis=1).where((lab[[f"mask_{c}" for c in LATERAL]] == 1).all(axis=1))
    lab["exp_med"] = lab.mcmjsw.where(lab.mask_mcmjsw == 1)
    d = d.merge(lab[["knee_id", "exp_med", "exp_lat"]], on="knee_id", how="left")

    k0 = d[(d.split == "train") & (d.xrkl == 0)]
    bm = {c: (float(np.nanpercentile(k0[f"exp_{c}"], 5)), float(np.nanmean(k0[f"exp_{c}"]))) for c in ("med", "lat")}

    def knee_pct(med, lat):
        pm, pl = jsn_percent(med, *bm["med"]), jsn_percent(lat, *bm["lat"])
        return np.where(np.isnan(pm), np.nan, np.fmax(pm, pl)), pm

    d["ref_pct"], _ = knee_pct(d.exp_med, d.exp_lat)
    d["cnn_pct"], d["cnn_med_pct"] = knee_pct(d.mcmjsw, d[LATERAL].min(axis=1))
    tr = pd.read_csv(os.path.join(P, "kl_traditional_test.csv"))
    d = d.merge(tr, on="knee_id", how="left")
    d["paper_pct"], d["paper_med_pct"] = knee_pct(d.medial_min_mm, d.lateral_min_mm)
    d["paper_kl"] = kl_from_rules(d.paper_pct, d.n_osteophytes)
    for c in ("ref", "cnn", "paper"):
        d[f"{c}_jsn"] = jsn_class(d[f"{c}_pct"])

    if not (d.knee_id.to_numpy() == f.knee_id[f.knee_id.isin(d.knee_id)].to_numpy()).all():
        raise SystemExit("feature rows and knee table are out of order")
    y, split = d.xrkl.to_numpy(int), d.split.to_numpy()
    va14, c14, m14 = fit_kl(X, y, split, [1, 2, 3, 4])
    va04, c04, m04 = fit_kl(X, y, split, [0, 1, 2, 3, 4])
    d["cnn_kl"], d["cnn_kl04"] = m14.predict(X), m04.predict(X)

    te = d[d.split == "test"]
    t14 = te[te.xrkl.between(1, 4)]
    prim_set = t14[t14.paper_kl.notna()]
    prim = paired_bootstrap(prim_set.xrkl.to_numpy(), prim_set.cnn_kl.to_numpy(), prim_set.paper_kl.to_numpy(),
                            prim_set.src_subject_id.to_numpy(), acc)
    verdict = interpret_kl(prim["lo"], prim["hi"])
    # added after the results were seen (2026-11-02): our Algorithm 6 finds almost no osteophytes, so the paper's KL
    # collapses to grade 1; an optimistic bound for the rule table treats the osteophyte requirement as always met
    ub = kl_from_rules(prim_set.paper_pct, np.full(len(prim_set), 9))
    ub_diff = paired_bootstrap(prim_set.xrkl.to_numpy(), prim_set.cnn_kl.to_numpy(), ub, prim_set.src_subject_id.to_numpy(), acc)

    L = ["# Makalenin kendi ölçütleriyle karşılaştırma: JSN ve KL derecesi\n",
         "_`scripts/31_kl_jsn_measure.py` ve `scripts/32_kl_jsn_evaluate.py` ile üretildi. Ön kayıt: "
         "`docs/design/2026-11-02-ek-analizler-tasarim.md` (C; sonuçlar hesaplanmadan yazıldı). Makalenin JSN yüzdesi "
         "(Denklem 2), araeklem osteofiti (Algoritma 6) ve KL kural tablosu (Tablo 4) makale metninden bizim tarafımızdan "
         "uygulandı. CNN yeniden eğitilmedi; KL sınıflandırıcısı CNN'in özellikleri üzerinde lojistik regresyon._\n",
         "## Referans değerler (train KL 0 dizleri, uzman, kırpıntı ölçeği)\n",
         f"- Medial: JSW_min (%5'lik dilim) {bm['med'][0]:.3f} mm, JSW_ort {bm['med'][1]:.3f} mm ({int(k0.exp_med.notna().sum())} diz).",
         f"- Lateral: JSW_min {bm['lat'][0]:.3f} mm, JSW_ort {bm['lat'][1]:.3f} mm ({int(k0.exp_lat.notna().sum())} diz).",
         f"- CNN KL sınıflandırıcısı: KL 1–4 için C = {c14} (val doğruluğu {va14:.3f}); KL 0–4 için C = {c04} (val {va04:.3f}).\n",
         "## Birincil sonuç (test, uzman KL 1–4, makale yönteminin derecelendirebildiği dizler)\n",
         f"- {len(prim_set)} diz ({prim_set.src_subject_id.nunique()} hasta); makale yöntemi KL 1–4 test dizlerinin "
         f"{len(prim_set)}/{len(t14)}'ini (%{100 * len(prim_set) / len(t14):.1f}) derecelendirebildi.",
         f"- Doğruluk: CNN **%{100 * acc(prim_set.xrkl, prim_set.cnn_kl):.1f}**, makale **%{100 * acc(prim_set.xrkl, prim_set.paper_kl):.1f}**.",
         f"- Fark **{100 * prim['diff']:+.1f} puan**, %95 GA [{100 * prim['lo']:+.1f}, {100 * prim['hi']:+.1f}] (hasta düzeyinde bootstrap, 2000 tekrar).",
         f"- **Yorum: {verdict}**",
         "- **Dikkat:** Makale yöntemi neredeyse her dize KL 1 veriyor, çünkü bizim Algoritma 6 uygulamamız neredeyse hiç "
         "osteofit bulmuyor (aşağıdaki osteofit tablosu). Farkın büyük bölümü bu uygulama sorunundan geliyor olabilir; "
         "bu kıyas makalenin osteofit adımına adil değildir.",
         f"- **Sonradan eklenen iyimser sınır (2026-11-02):** Osteofit şartı her dizde sağlanmış sayılırsa (KL = JSN bandı) "
         f"makale yönteminin doğruluğu %{100 * acc(prim_set.xrkl, ub):.1f}; CNN ile farkı {100 * ub_diff['diff']:+.1f} puan "
         f"[{100 * ub_diff['lo']:+.1f}, {100 * ub_diff['hi']:+.1f}].",
         f"- Bütün KL 1–4 test dizlerinde CNN doğruluğu %{100 * acc(t14.xrkl, t14.cnn_kl):.1f} ({len(t14)} diz). "
         f"KL 0–4 sınıflandırıcısı bütün test dizlerinde %{100 * acc(te.xrkl, te.cnn_kl04):.1f} ({len(te)} diz).",
         "- Makale %72,27 bildiriyor; o sayı 450 seçilmiş görüntüde (Chen 2018), doğrudan kıyaslanmaz.\n",
         "## Derece başına doğruluk (duyarlılık, birincil küme)\n", "| Uzman KL | Diz | CNN | Makale |", "|---|---|---|---|"]
    L[-2:] = ["| Uzman KL | Diz | CNN | Makale | Makale, iyimser sınır |", "|---|---|---|---|---|"]
    for g in (1, 2, 3, 4):
        s = prim_set[prim_set.xrkl == g]
        L.append(f"| {g} | {len(s)} | %{100 * acc(s.xrkl, s.cnn_kl):.1f} | %{100 * acc(s.xrkl, s.paper_kl):.1f} | "
                 f"%{100 * acc(s.xrkl, ub[(prim_set.xrkl == g).to_numpy()]):.1f} |")
    for name, col in (("CNN", "cnn_kl"), ("Makale", "paper_kl")):
        cm = confusion_matrix(prim_set.xrkl, prim_set[col].astype(int), labels=[1, 2, 3, 4])
        L += ["", f"**Karışıklık matrisi — {name}** (satır: uzman KL 1–4, sütun: tahmin 1–4)\n",
              "| | 1 | 2 | 3 | 4 |", "|---|---|---|---|---|"]
        L += [f"| {g} | " + " | ".join(str(v) for v in row) + " |" for g, row in zip((1, 2, 3, 4), cm)]
    L += ["", "## JSN sınıfı (test; referans = uzmanın mm'sinden aynı formülle hesaplanan sınıf)\n",
          "| Yöntem | Diz | Doğruluk | Ağırlıklı kappa |", "|---|---|---|---|"]
    for name, col in (("CNN", "cnn_jsn"), ("Makale", "paper_jsn")):
        s = te.dropna(subset=["ref_jsn", col])
        L.append(f"| {name} | {len(s)} | %{100 * acc(s.ref_jsn, s[col]):.1f} | "
                 f"{cohen_kappa_score(s.ref_jsn.astype(int), s[col].astype(int), weights='quadratic'):.3f} |")
    both = te.dropna(subset=["ref_jsn", "cnn_jsn", "paper_jsn"])
    jb = paired_bootstrap(both.ref_jsn.to_numpy(), both.cnn_jsn.to_numpy(), both.paper_jsn.to_numpy(),
                          both.src_subject_id.to_numpy(), acc)
    L += ["", f"- Kafa kafaya ({len(both)} diz): doğruluk farkı CNN − makale = {100 * jb['diff']:+.1f} puan "
          f"[{100 * jb['lo']:+.1f}, {100 * jb['hi']:+.1f}].",
          f"- OARSI medial JSN derecesi (`xrjsm`) ile Spearman (medial JSN yüzdesi, test): CNN "
          f"{spearmanr(*te.dropna(subset=['xrjsm', 'cnn_med_pct'])[['xrjsm', 'cnn_med_pct']].to_numpy().T).statistic:.3f}, "
          f"makale {spearmanr(*te.dropna(subset=['xrjsm', 'paper_med_pct'])[['xrjsm', 'paper_med_pct']].to_numpy().T).statistic:.3f}.\n",
          "## Makale yönteminin araeklem osteofiti sayısı (test)\n",
          f"- İz r4–r5 bölgesine ulaşan diz: {int((te.n_r45_cols > 0).sum())}/{int(te.n_r45_cols.notna().sum())}.\n",
          "| Uzman KL | Diz | Ortalama osteofit | ≥1 osteofit | ≥2 osteofit |", "|---|---|---|---|---|"]
    for g in range(5):
        s = te[(te.xrkl == g) & te.n_osteophytes.notna()]
        L.append(f"| {g} | {len(s)} | {s.n_osteophytes.mean():.2f} | %{100 * (s.n_osteophytes >= 1).mean():.1f} | "
                 f"%{100 * (s.n_osteophytes >= 2).mean():.1f} |")
    L += ["", "## Sınırlılıklar (ön kayıt C)\n",
          "- OAI'de araeklem osteofiti için referans yok; osteofit tespiti doğrudan doğrulanamadı.",
          "- Makalenin Algoritma 6'sı ayrıntısız; birleşik kenar kuralı bizim izimizde uygulanamadı (birleşik sütunlar "
          "izden çıkarılıyor). Bu uygulama yorum içerir; makalenin kendi kodu değildir. İz, sütundan sütuna en fazla 2 "
          "satır ilerleyerek ve eksik parçaları ara değerle doldurarak kurulduğu için araeklem bölgesindeki keskin tepeleri "
          "büyük olasılıkla yumuşatıyor; osteofitin neredeyse hiç bulunamamasının olası nedeni bu.",
          "- KL sınıflandırıcısı, train dizlerini eğitimde görmüş tam modelin özellikleriyle eğitildi (train'de iyimser "
          "özellikler); test dizleri temiz.",
          "- Makalenin %72,27'si seçilmiş 450 görüntüde; bizim sayılarımız seçilmemiş OAI test dizlerinde.",
          "- Test dizleri daha önce Parça 1'de kullanıldı; burada yeni bir soru soruldu ve seçimler yalnızca train/val'de yapıldı.\n"]
    with open(os.path.join(ROOT, "reports/kl_jsn_karsilastirma.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("primary:", prim, "n", len(prim_set))
    print("verdict:", verdict)


if __name__ == "__main__":
    main()
