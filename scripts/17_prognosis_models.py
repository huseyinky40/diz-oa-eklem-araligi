"""Part 2 models: 4-year medial mJSW loss from baseline information, four pre-specified feature sets.

For each set (A, A+G, B, B+G) and task (bin: loss >= 0.7 mm; reg: delta_mm): linear and gbm are tuned on
train (GroupKFold by patient), the better one on val is kept (fit on train only), and test is predicted
once. All four sets are reported whatever the outcome. Main question: does B+G beat B?

Outputs: reports/part2_prognosis.md, reports/figures/part2_{roc,calibration,importance}.png,
         data/processed/part2_test_predictions.csv
"""
import os
import sys

import matplotlib
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, r2_score, roc_curve

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.metrics import auc, brier, mae, paired_bootstrap  # noqa: E402
from kneeoa.prognosis import EVENT_MM, LIMITATIONS, feature_sets, interpret_main, select_and_predict  # noqa: E402

FD = os.path.join(ROOT, "data/processed/feature_dictionary.csv")
FIG = os.path.join(ROOT, "reports/figures")
SETS = ["A", "A+G", "B", "B+G"]
COMPARE = [("B+G", "B", "ana soru"), ("A+G", "A", ""), ("A+G", "B", ""), ("B", "A", "")]


def main():
    os.makedirs(FIG, exist_ok=True)
    cohort = pd.read_csv(os.path.join(ROOT, "data/processed/part2_cohort.csv"))
    feats = pd.read_csv(os.path.join(ROOT, "data/processed/part2_features.csv"))
    d = feats.merge(cohort[["knee_id", "src_subject_id", "event", "delta_mm"]], on="knee_id", validate="1:1")
    sets = feature_sets(list(feats.columns), FD)
    ys = {"bin": d.event.astype(bool), "reg": d.delta_mm}
    te = d.split == "test"
    res = {(s, t): select_and_predict(d, ys[t], sets[s], t) for s in SETS for t in ("bin", "reg")}
    for (s, t), r in res.items():
        print(s, t, r["kind"], {k: round(v, 3) for k, v in r["val_score"].items()}, flush=True)

    yb, yr, grp, kl = ys["bin"][te].to_numpy(), ys["reg"][te].to_numpy(), d.src_subject_id[te].to_numpy(), d.xrkl[te].to_numpy()
    pb = {s: res[(s, "bin")]["test_pred"] for s in SETS}
    pr = {s: res[(s, "reg")]["test_pred"] for s in SETS}
    pd.DataFrame({"knee_id": d.knee_id[te].values, "event": yb, "delta_mm": yr,
                  **{f"prob_{s}": pb[s] for s in SETS}, **{f"pred_delta_{s}": pr[s] for s in SETS}}).to_csv(
        os.path.join(ROOT, "data/processed/part2_test_predictions.csv"), index=False)

    main_rows = [{"set": s, "n_features": len(sets[s]), "bin_model": res[(s, "bin")]["kind"],
                  "val_auc": res[(s, "bin")]["val_score"][res[(s, "bin")]["kind"]],
                  "auc": auc(yb, pb[s]), "pr_auc": average_precision_score(yb, pb[s]), "brier": brier(yb, pb[s]),
                  "reg_model": res[(s, "reg")]["kind"], "val_mae": res[(s, "reg")]["val_score"][res[(s, "reg")]["kind"]],
                  "mae": mae(yr, pr[s]), "r2": r2_score(yr, pr[s])} for s in SETS]
    tab = pd.DataFrame(main_rows)
    comp = []
    for a, b, note in COMPARE:
        da = paired_bootstrap(yb, pb[a], pb[b], grp, auc)
        dm = paired_bootstrap(yr, pr[a], pr[b], grp, mae)
        comp.append({"cmp": f"{a} − {b}", "note": note, **{f"auc_{k}": v for k, v in da.items()},
                     **{f"mae_{k}": v for k, v in dm.items()}})
    comp = pd.DataFrame(comp)
    main_q = comp.iloc[0]
    verdict = interpret_main(main_q.auc_lo, main_q.auc_hi)
    subs = []
    for name, sel in [("KL 0–1", np.isin(kl, [0, 1])), ("KL ≥ 2", kl >= 2)]:
        subs.append({"group": name, "n": int(sel.sum()), "events": int(yb[sel].sum()),
                     **{s: auc(yb[sel], pb[s][sel]) for s in SETS}})
    subs = pd.DataFrame(subs)

    for name, title, xlabel, ylabel in [
            ("roc", "ROC (test)", "1 − özgüllük", "Duyarlılık"),
            ("calibration", "Kalibrasyon (test, ondalık dilimler)", "Tahmin edilen olasılık", "Gözlenen oran")]:
        fig, ax = plt.subplots(figsize=(5.5, 4.5))
        for s in SETS:
            if name == "roc":
                fpr, tpr, _ = roc_curve(yb, pb[s])
                ax.plot(fpr, tpr, label=f"{s} (AUC {auc(yb, pb[s]):.3f})")
            else:
                fp, mp = calibration_curve(yb, pb[s], n_bins=10, strategy="quantile")
                ax.plot(mp, fp, marker="o", ms=3, label=s)
        ax.plot([0, 1], [0, 1], color="#999", lw=1)
        ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(FIG, f"part2_{name}.png"), dpi=130)
        plt.close(fig)

    m = res[("B+G", "bin")]["model"]
    Xte = d.loc[te, sets["B+G"]]
    pi = permutation_importance(m, Xte, yb, scoring="roc_auc", n_repeats=20, random_state=2026)
    imp = pd.DataFrame({"feature": Xte.columns, "drop_auc": pi.importances_mean, "sd": pi.importances_std})
    imp = imp.sort_values("drop_auc", ascending=False).head(15)
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.barh(imp.feature[::-1], imp.drop_auc[::-1], xerr=imp.sd[::-1], color="#3b6ea5")
    ax.set(title="B+G — permütasyon önemi (test, ilişki)", xlabel="AUC düşüşü")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "part2_importance.png"), dpi=130)
    plt.close(fig)

    def fmt(v):
        return f"{v:.3f}" if isinstance(v, (float, np.floating)) else str(v)

    L = ["# Parça 2 — 4 yıllık medial eklem aralığı kaybının tahmini\n",
         "_`scripts/17_prognosis_models.py` ile üretildi. Dört özellik seti önceden belirlendi; hepsi aynı şekilde "
         "eğitildi ve sonuçtan bağımsız olarak raporlanıyor. Test kümesi bir kez kullanıldı._\n",
         f"- Kohort: {len(d)} diz (test {int(te.sum())}, test olay {int(yb.sum())}). Olay: 48 ayda medial mJSW "
         f"kaybı ≥ {-EVENT_MM} mm. Sürekli hedef: `delta_mm`.",
         "- Her set ve görev için `linear` ve `gbm` train'de (hasta düzeyinde GroupKFold 5) ayarlandı, val'de "
         "iyi olan seçildi (yalnızca train ile eğitilmiş hâli), test bir kez tahmin edildi.\n",
         "## Ana tablo (test)\n",
         "| Set | Özellik | Model (ikili) | val AUC | AUC | PR-AUC | Brier | Model (sürekli) | val MAE | MAE (mm) | R² |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in tab.itertuples():
        L.append(f"| {r.set} | {r.n_features} | {r.bin_model} | {r.val_auc:.3f} | {r.auc:.3f} | {r.pr_auc:.3f} | "
                 f"{r.brier:.3f} | {r.reg_model} | {r.val_mae:.3f} | {r.mae:.3f} | {r.r2:.3f} |")
    L += ["", "## Eşleştirilmiş farklar (test, hasta düzeyinde bootstrap, 2000 tekrar)\n",
          "| Karşılaştırma | ΔAUC | %95 GA | ΔMAE (mm) | %95 GA |", "|---|---|---|---|---|"]
    for r in comp.itertuples():
        L.append(f"| {r.cmp}{' (' + r.note + ')' if r.note else ''} | {r.auc_diff:+.3f} | [{r.auc_lo:+.3f}, {r.auc_hi:+.3f}] | "
                 f"{r.mae_diff:+.3f} | [{r.mae_lo:+.3f}, {r.mae_hi:+.3f}] |")
    L += ["", f"**Ana soru (B+G − B), tasarım 8.5'e göre yorum:** {verdict}\n",
          "_ΔMAE negatifse ilk set daha iyi (daha küçük hata)._\n",
          "## Alt gruplar (test AUC)\n", "| Grup | n | Olay | " + " | ".join(SETS) + " |", "|---|---|---|" + "---|" * len(SETS)]
    for r in subs.itertuples(index=False):
        L.append(f"| {r[0]} | {r[1]} | {r[2]} | " + " | ".join(fmt(v) for v in r[3:]) + " |")
    L += ["", "## Permütasyon önemi (B+G, ikili görev, test; ilk 15)\n",
          "_Bunlar ilişkidir, nedensellik değil. Birbiriyle ilişkili özellikler önemi paylaşır._\n",
          "| Özellik | AUC düşüşü | SS |", "|---|---|---|"]
    for r in imp.itertuples():
        L.append(f"| `{r.feature}` | {r.drop_auc:.4f} | {r.sd:.4f} |")
    L += ["", "## 0,7 mm eşiğinin kaynağı\n",
          "FNIH OA Biomarkers Consortium, OAI içindeki iç içe vaka-kontrol çalışmasında radyografik ilerlemeyi "
          "baseline'dan 24, 36 veya 48. aya medial tibiofemoral minimum JSW'de ≥ 0,7 mm kayıp olarak tanımladı; "
          "eşik, OAI'deki sağlıklı referans dizlerin 12 aylık mJSW değişim dağılımından türetildi (Eckstein ve ark., "
          "Arthritis Rheumatol 2015; Kraus ve ark., Ann Rheum Dis 2017). Kaynak ikincil özetlerle doğrulandı; "
          "birincil tanım makalesinin tam metni bu çalışmada açılmadı. Biz yalnızca 48. ay (V06) penceresini kullandık.\n",
          "## Sınırlılıklar\n", *[f"- {x}" for x in LIMITATIONS], "",
          "![ROC](figures/part2_roc.png) ![Kalibrasyon](figures/part2_calibration.png)\n",
          "![Permütasyon önemi](figures/part2_importance.png)\n"]
    with open(os.path.join(ROOT, "reports/part2_prognosis.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print(tab.round(3).to_string(index=False))
    print(comp.round(3).to_string(index=False))
    print("verdict:", verdict)


if __name__ == "__main__":
    main()
