"""Early-progression (erken) experiment, evaluation (pre-registered: docs/design/2026-11-01-erken-ilerleme-tasarim.md).

  outcome   : event_12_48 = (E48 - E12) <= -0.7 mm; sensitivity outcome event_24_48 = (E48 - E24) <= -0.7 mm
  models    : the Part 2 procedure (kneeoa.prognosis.select_and_predict, binary) on the prediction set:
              B, B+ΔC, B+ΔE, A+G, A+G+ΔC; B+ΔT on the traditional subset (its train knees only)
  primary   : test, AUC(B+ΔC) - AUC(B), patient-level paired bootstrap (2000, seed 2026) -> interpret_early
  secondary : design section 11, items 1-6 (descriptive)
  added after the results were seen (2026-11-02, descriptive): direction of the association between the 0-12 month
              change and the later change (Spearman, ΔC tertiles), because a shared 12-month image can create it

Outputs: reports/erken_ilerleme.md, reports/figures/erken_roc.png, reports/figures/erken_degisim_dagilim.png
"""
import os
import sys

import matplotlib
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_curve

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.erken import add_changes, add_outcomes, expert_reading, interpret_early, prediction_set  # noqa: E402
from kneeoa.metrics import auc, paired_bootstrap  # noqa: E402
from kneeoa.prognosis import feature_sets, select_and_predict  # noqa: E402
from kneeoa.takip import change_agreement, head_to_head, srm, to_raw  # noqa: E402

FIG = os.path.join(ROOT, "reports/figures")
FD = os.path.join(ROOT, "data/processed/feature_dictionary.csv")
FEATS = os.path.join(ROOT, "data/processed/part2_features.csv")
DC, DE, DT = "d12_cnn", "d12_expert", "d12_trad"


def fit(feats, y, models):
    """select_and_predict for each model on the same rows; test predictions as a Series on the test index."""
    te = feats.split == "test"
    out = {}
    for name, cols in models.items():
        r = select_and_predict(feats, y, cols, "bin")
        out[name] = {"kind": r["kind"], "val_auc": r["val_score"][r["kind"]],
                     "pred": pd.Series(r["test_pred"], index=feats.index[te])}
        print(f"{name}: {r['kind']}, val AUC {out[name]['val_auc']:.3f}", flush=True)
    return out


def diff(y, a, b, groups, idx=None):
    """AUC(a) - AUC(b) on test knees idx (default: every test knee of a), patient-level paired bootstrap."""
    idx = a["pred"].index if idx is None else idx
    return paired_bootstrap(y[idx].to_numpy(), a["pred"][idx].to_numpy(), b["pred"][idx].to_numpy(),
                            groups[idx].to_numpy(), auc)


def main():
    os.makedirs(FIG, exist_ok=True)
    m = pd.read_csv(os.path.join(ROOT, "data/processed/erken_measurements.csv"))
    raw = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt"), sep="\t",
                      skiprows=[1], low_memory=False)
    d = (m.merge(expert_reading(raw, "V01", "mjsw12"), on=["src_subject_id", "side"], how="left", validate="1:1")
          .merge(expert_reading(raw, "V03", "mjsw24"), on=["src_subject_id", "side"], how="left", validate="1:1"))
    d = add_changes(add_outcomes(d))

    sets = feature_sets(list(pd.read_csv(FEATS, nrows=0).columns), FD)
    feats = pd.read_csv(FEATS).merge(
        d[["knee_id", "src_subject_id", DC, DE, DT, "mjsw12", "event_12_48", "event_24_48"]], on="knee_id",
        validate="1:1")
    ps = prediction_set(feats).reset_index(drop=True)
    if ps.event_12_48.isna().any():
        raise SystemExit("prediction set has knees without a 12-48 month outcome")
    y, grp = ps.event_12_48.astype(bool), ps.src_subject_id
    B, AG = sets["B"], sets["A+G"]
    models = {"B": B, "B+ΔC": B + [DC], "B+ΔE": B + [DE], "A+G": AG, "A+G+ΔC": AG + [DC]}
    res = fit(ps, y, models)
    prim = diff(y, res["B+ΔC"], res["B"], grp)
    verdict = interpret_early(prim["lo"], prim["hi"])

    s24 = ps[ps.event_24_48.notna()]
    y24 = s24.event_24_48.astype(bool)
    res24 = fit(s24, y24, {k: models[k] for k in ("B", "B+ΔC", "B+ΔE")})
    st = ps[ps[DT].notna()]
    rt = fit(st, y[st.index], {"B+ΔT": B + [DT]})["B+ΔT"]
    it = rt["pred"].index
    comps = [("B+ΔC − B (birincil)", "12–48", prim),
             ("B+ΔE − B", "12–48", diff(y, res["B+ΔE"], res["B"], grp)),
             ("B+ΔC − B+ΔE", "12–48", diff(y, res["B+ΔC"], res["B+ΔE"], grp)),
             ("B+ΔC − B", "24–48", diff(y24, res24["B+ΔC"], res24["B"], grp)),
             ("B+ΔE − B", "24–48", diff(y24, res24["B+ΔE"], res24["B"], grp)),
             ("B+ΔC − B+ΔE", "24–48", diff(y24, res24["B+ΔC"], res24["B+ΔE"], grp)),
             ("A+G+ΔC − A+G", "12–48", diff(y, res["A+G+ΔC"], res["A+G"], grp)),
             ("B+ΔT − B (geleneksel alt kümesi)", "12–48", diff(y, rt, res["B"], grp, it)),
             ("B+ΔC − B+ΔT (geleneksel alt kümesi)", "12–48", diff(y, res["B+ΔC"], rt, grp, it))]

    # 0-12 month change measurement (val + test), single-visit V01 accuracy
    vt = d[d.split.isin(["val", "test"]) & d.mjsw12.notna()].copy()
    vt["c12"] = to_raw(vt.cnn1_mcmjsw, vt.impixsz1, vt.spacing1)
    vt["t12"] = to_raw(vt.trad1_med_alg3, vt.impixsz1, vt.spacing1)
    tr = d[(d.split == "train") & d.mjsw12.notna()]
    meas = [("CNN (val + test)", vt, DC, "c12"), ("Geleneksel (val + test)", vt, DT, "t12"), ("CNN (train)", tr, DC, None)]
    mrows = []
    for name, g, col, single in meas:
        a = change_agreement(g[DE], g[col])
        same = g[g[col].notna()]
        s1 = change_agreement(g.mjsw12, g[single]) if single else {"mae": float("nan"), "ccc": float("nan")}
        mrows.append({"name": name, "n": a["n"], "mae": a["mae"], "bias": a["bias"], "ccc": a["ccc"],
                      "srm": srm(g[col]), "srm_exp": srm(same[DE]), "mae12": s1["mae"], "ccc12": s1["ccc"]})
    h2h = head_to_head(vt, DE, DC, DT, "src_subject_id")

    # figures
    fig, ax = plt.subplots(figsize=(5.2, 4.6))
    te = ps.split == "test"
    for name in ("B", "B+ΔC", "B+ΔE"):
        fpr, tpr, _ = roc_curve(y[te], res[name]["pred"])
        ax.plot(fpr, tpr, label=f"{name} (AUC {auc(y[te], res[name]['pred']):.3f})")
    ax.plot([0, 1], [0, 1], color="#999", lw=0.8, ls=":")
    ax.set(title="12–48 ay ilerleme, test", xlabel="1 − özgüllük", ylabel="Duyarlılık")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "erken_roc.png"), dpi=130)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(5.2, 4.6))
    ax.scatter(vt[DE], vt[DC], s=6, alpha=0.4)
    lim = [min(vt[DE].min(), vt[DC].min()), max(vt[DE].max(), vt[DC].max())]
    ax.plot(lim, lim, color="#c33", lw=0.8, ls="--")
    ax.set(title="0–12 ay değişim (val + test)", xlabel="Uzman Δ (mm)", ylabel="CNN Δ (mm)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "erken_degisim_dagilim.png"), dpi=130)
    plt.close(fig)

    # report
    cov = [("Kohort dizleri", len(d), d.src_subject_id.nunique()),
           ("12. ay kırpıntısı kullanılabilir", int(d.usable1.sum()), d[d.usable1].src_subject_id.nunique()),
           ("Uzmanın 12. ay okuması var", int(d.mjsw12.notna().sum()), d[d.mjsw12.notna()].src_subject_id.nunique()),
           ("Tahmin kümesi", len(ps), ps.src_subject_id.nunique()),
           ("24–48 alt kümesi (E24 var)", len(s24), s24.src_subject_id.nunique()),
           ("Geleneksel alt kümesi (ΔT var)", len(st), st.src_subject_id.nunique())]
    L = ["# Erken ilerleme: 12. ay değişimiyle sonraki 3 yılın tahmini\n",
         "_`scripts/27_erken_evaluate.py` ile üretildi. Ön kayıt: `docs/design/2026-11-01-erken-ilerleme-tasarim.md` "
         "(12. ay görüntüleri ve ölçümleri görülmeden yazıldı). CNN yeniden eğitilmedi; tahmin modelleri Parça 2'nin "
         "yordamıyla (train'de ayar, val'de seçim) kuruldu, test bir kez değerlendirildi._\n",
         "## Tanımlar\n",
         "- **Olay (12–48):** uzmanın 48. ay − 12. ay medial minimum JSW farkı ≤ −0,7 mm. **Olay (24–48):** 48. ay − 24. ay.",
         "- **ΔC / ΔT / ΔE:** CNN'in / geleneksel yöntemin / uzmanın 0–12 ay değişimi, OAI ham ölçeğinde.",
         "- **B:** klinik bilgiler ve uzmanın başlangıç okumaları (Parça 2). **A+G:** klinik bilgiler ve başlangıç "
         "görüntüsünün CNN özellikleri (uzmansız).\n",
         "## Kapsam\n", "| Küme | Diz | Hasta |", "|---|---|---|"]
    L += [f"| {n} | {k} | {p} |" for n, k, p in cov]
    L += ["", "| Grup | Tahmin kümesi | Olay (12–48) | Olay oranı |", "|---|---|---|---|"]
    for s in ("train", "val", "test"):
        g = ps[ps.split == s]
        L.append(f"| {s} | {len(g)} | {int(g.event_12_48.sum())} | %{100 * g.event_12_48.mean():.1f} |")
    L += ["", "## Birincil sonuç (test)\n",
          f"- AUC(B) = {auc(y[te], res['B']['pred']):.3f}; AUC(B + ΔC) = {auc(y[te], res['B+ΔC']['pred']):.3f}.",
          f"- Fark **{prim['diff']:+.3f}**, %95 GA [{prim['lo']:+.3f}, {prim['hi']:+.3f}] (hasta düzeyinde bootstrap, 2000 tekrar).",
          f"- **Yorum: {verdict}**",
          "- **Dikkat:** Aşağıdaki sonradan eklenen yön analizine göre bu kazancın büyük olasılıkla büyük bölümü, ortak 12. ay "
          "görüntüsünün yarattığı ortalamaya dönüş yanılsamasından geliyor; 12. ay okumasını içermeyen adil kıyasta (24–48) "
          "ΔC'nin katkısı yok.\n",
          "## Modeller (test)\n", "| Model | Sonuç | Seçilen tür | val AUC | Test diz | Test olay | Test AUC |", "|---|---|---|---|---|---|---|"]
    for out, yy, tag in ((res, y, "12–48"), (res24, y24, "24–48"), ({"B+ΔT": rt}, y, "12–48")):
        for name, r in out.items():
            idx = r["pred"].index
            L.append(f"| {name} | {tag} | {r['kind']} | {r['val_auc']:.3f} | {len(idx)} | {int(yy[idx].sum())} | "
                     f"{auc(yy[idx], r['pred']):.3f} |")
    L += ["", "## Eşleştirilmiş AUC farkları (test; birincil dışındakiler tanımlayıcı)\n",
          "| Karşılaştırma | Sonuç | ΔAUC | %95 GA |", "|---|---|---|---|"]
    L += [f"| {n} | {o} | {c['diff']:+.3f} | [{c['lo']:+.3f}, {c['hi']:+.3f}] |" for n, o, c in comps]
    dd = prediction_set(d).assign(d12_24=lambda x: (x.mjsw24 - x.mjsw12).round(3))
    L += ["", "## Yön analizi — sonradan eklenen tanımlayıcı analiz\n",
          "_Sonuçlar görüldükten sonra eklendi (2026-11-02): 24–48 sonucunda katkı çıkmaması, birincil kazancın ortak 12. ay "
          "görüntüsünden doğan bir ortalamaya dönüş yanılsaması olup olmadığını sormayı gerektirdi. Birincil sonuç ve "
          "karar cümlesi değişmedi. Δ negatif = daralma; Spearman negatif = ilk yıl daha çok daralan dizde sonraki "
          "değişim daha az daralma yönünde._\n",
          "| Grup | İlk yıl değişimi | 12–24 ay Δ | 24–48 ay Δ | 12–48 ay Δ |", "|---|---|---|---|---|"]
    for grp_name, g in (("test", dd[dd.split == "test"]), ("train", dd[dd.split == "train"])):
        for x, lab in ((DC, "CNN (ΔC)"), (DE, "uzman (ΔE)")):
            rho = [spearmanr(*g[[x, y]].dropna().to_numpy().T).statistic for y in ("d12_24", "d24_48", "d12_48")]
            L.append(f"| {grp_name} | {lab} | {rho[0]:+.3f} | {rho[1]:+.3f} | {rho[2]:+.3f} |")
    tt = dd[dd.split == "test"].assign(t=lambda x: pd.qcut(x[DC], 3, labels=["en çok daralan", "orta", "en az daralan / genişleyen"]))
    L += ["", "| Test, ΔC'nin üçte biri | Diz | Ortalama ΔC (mm) | Olay (12–48) | Olay (24–48) |", "|---|---|---|---|---|"]
    for k, g in tt.groupby("t", observed=True):
        e24 = g.event_24_48.dropna().astype(float)
        L.append(f"| {k} | {len(g)} | {g[DC].mean():+.3f} | %{100 * g.event_12_48.astype(float).mean():.1f} | %{100 * e24.mean():.1f} |")
    L += ["", "- 12. ay okumasını paylaşan aralıklarda (12–24, 12–48) ilişki ters yönde; paylaşmayan aralıkta (24–48) zayıf ve "
          "doğru yönde. Birincil kazancın büyük olasılıkla büyük bölümü bu ters yönlü ilişkiden, yani ortak 12. ay görüntüsünün "
          "yarattığı ortalamaya dönüşten geliyor: 12. ayda genişlemiş görünen dizlerde 12–48 olay oranı en yüksek.",
          "- En çok daralan üçte birde 24–48 olay oranı orta gruptan yüksek; zayıf ama gerçek bir sinyal olabilir. Ancak adil "
          "kıyas olan 24–48 sonucunda ΔC, B'nin bildiklerine bir şey katmadı.\n",
          "## 0–12 ay değişiminin ölçümü (uzmana karşı)\n",
          "| Yöntem | Diz | MAE_Δ (mm) | Sapma | CCC_Δ | SRM | Uzman SRM (aynı dizler) | 12. ay MAE | 12. ay CCC |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in mrows:
        L.append(f"| {r['name']} | {r['n']} | {r['mae']:.3f} | {r['bias']:+.3f} | {r['ccc']:.3f} | {r['srm']:.3f} | "
                 f"{r['srm_exp']:.3f} | {r['mae12']:.3f} | {r['ccc12']:.3f} |")
    L += ["", f"- Kafa kafaya (val + test, iki yöntemin de ölçtüğü {h2h['n']} diz): MAE_Δ(CNN) − MAE_Δ(geleneksel) = "
          f"{h2h['diff']:+.3f} mm, %95 GA [{h2h['lo']:+.3f}, {h2h['hi']:+.3f}].",
          "- 12. ay MAE / CCC: yöntemin 12. ay ölçümü (ham ölçek) ile uzmanın 12. ay okuması.\n",
          "### 12. ay ölçek oranı (impixsz / piksel aralığı, üreticiye göre ortanca)\n",
          "| Üretici | Diz | Oran |", "|---|---|---|"]
    rr = d[d.usable1].assign(r=lambda x: x.impixsz1 / x.spacing1).groupby("manufacturer1").r
    L += [f"| {k} | {n} | {v:.4f} |" for (k, n), v in zip(rr.size().items(), rr.median())]
    L += ["", "## Sınırlılıklar (ön kayıt §12, 2026-11-02 düzeltmesiyle)\n",
          "- 12. ay görüntüsü hem CNN'in değişiminde hem 12–48 sonucunda (uzman okumasıyla) yer alıyor. Ön kayıtta bunun "
          "ΔC'nin katkısını küçük göstereceği yazılmıştı; bu akıl yürütme yanlıştı. Ortak görüntü ΔC ile sonuç arasında ters "
          "yönlü bir ilişki yaratır ve AUC bu ilişkiyi de katkı sayar (yukarıdaki yön analizi). ΔE'de aynı okuma hem tahminde "
          "hem sonuçta olduğu için etki orada daha güçlü. Adil kıyas 24–48 satırlarıdır.",
          "- İlk yıldaki ortalama değişim küçük, CNN'in tek ölçüm hatası bundan büyük.",
          "- −0,7 mm eşiği burada 3 yıl (24–48'de 2 yıl) için kullanıldı; Parça 2'de 4 yıldı.",
          "- Test dizleri daha önce Parça 2'de, takipte ve güvensizlik skorunda kullanıldı; burada yeni bir soru soruldu "
          "ve bütün seçimler train/val'de yapıldı.",
          "- Geleneksel yöntemin kapsamı sınırlı; karşılaştırması yalnızca alt kümede.",
          "- Sonuçlar OAI içi; 12. ay cihazları başlangıçtakilerle aynı.\n",
          "![ROC](figures/erken_roc.png) ![0–12 ay değişim](figures/erken_degisim_dagilim.png)\n"]
    with open(os.path.join(ROOT, "reports/erken_ilerleme.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    print("primary:", prim)
    print("verdict:", verdict)


if __name__ == "__main__":
    main()
