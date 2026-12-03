"""X-ray figures for the course report (teslim/rapor/report_en.md). Knees are picked by fixed rules, never by result.

  fig_kl_examples.png    : first test knee (by knee_id) with a medial label for each expert KL grade 0-4
  fig_traditional.png    : the paper's pipeline step by step on the first test KL 2 knee it measured
  fig_followup.png       : first test knee (by knee_id) that progressed (expert 4-year change <= -0.7 mm) and is usable
                           at V00, V01 and V06
  fig_uncertainty.png    : the test knee with the median and the one with the largest six-model disagreement
  fig_heatmaps.png       : Grad-CAM (scripts/33) on the first test knee of each KL grade and the 2 largest errors
English charts without images go to teslim/rapor/figures/ (charts()); the bars of fig_trap.png are the test
percentages reported in reports/erken_ilerleme.md (direction analysis).

Outputs go to teslim/rapor/figures_xray/ (git-ignored: they contain OAI X-ray images). No patient or knee ids are
printed on the figures.
"""
import os
import sys

import cv2
import matplotlib
import numpy as np
import pandas as pd
import torch

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.crops import oriented_crop  # noqa: E402
from kneeoa.reliability import spread  # noqa: E402
from kneeoa.takip import to_raw  # noqa: E402
from kneeoa.traditional.dexined import dexined_edges, load_dexined  # noqa: E402
from kneeoa.traditional.edges import binarize, compartment_minima, region_bounds, trace_femur_tibia  # noqa: E402
from kneeoa.traditional.pipeline import CROP_MM, CROP_PX, locate_roi, prepared, reference_from_train  # noqa: E402
from kneeoa.visits import visit_paths  # noqa: E402

OUT = os.path.join(ROOT, "teslim/rapor/figures_xray")
P = os.path.join(ROOT, "data/processed")
MODELS = ["m_full"] + [f"m_fold{k}" for k in range(5)]


def show(ax, crop_file, knee, title):
    a = oriented_crop(crop_file if os.path.isabs(crop_file) else os.path.join(ROOT, crop_file), knee).astype(float)
    lo, hi = np.percentile(a[200:800, 200:800], [1, 99])
    ax.imshow(np.clip((a - lo) / max(hi - lo, 1e-6), 0, 1), cmap="gray")
    ax.set_title(title, fontsize=8)
    ax.axis("off")


def main():
    os.makedirs(OUT, exist_ok=True)
    lab = pd.read_csv(os.path.join(P, "jsw_labels_v00.csv"))
    kl = pd.read_csv(os.path.join(P, "knee_labels_v00.csv"))[["knee_id", "xrkl"]]
    full = pd.read_csv(os.path.join(P, "part1_cnn_preds.csv"))
    full = full[full.source == "full"][["knee_id", "mcmjsw"]].rename(columns={"mcmjsw": "cnn"})
    te = (lab[(lab.split == "test") & (lab.mask_mcmjsw == 1)].merge(kl, on="knee_id").merge(full, on="knee_id")
          .sort_values("knee_id"))

    # 1) one knee per KL grade
    fig, axes = plt.subplots(1, 5, figsize=(12.5, 2.9))
    for ax, g in zip(axes, range(5)):
        r = te[te.xrkl == g].iloc[0]
        show(ax, r.crop_file, r.knee, f"KL {g}: expert {r.mcmjsw:.2f} mm, CNN {r.cnn:.2f} mm")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_kl_examples.png"), dpi=130)
    plt.close(fig)

    # 2) the paper's pipeline step by step
    tr = pd.read_csv(os.path.join(P, "part1_traditional_test_alg3.csv"))
    r = te[(te.xrkl == 2) & te.knee_id.isin(tr.dropna(subset=["medial_min_mm"]).knee_id)].iloc[0]
    gap_mm, tpl = reference_from_train(lab[lab.mask_mcmjsw == 1].merge(kl, on="knee_id", how="left"))
    model = load_dexined(os.path.join(ROOT, "data/models/dexined/DexiNed_BIPED_10.pth"),
                         "mps" if torch.backends.mps.is_available() else "cpu")
    px, fov = 224, 100
    mm_per_px = fov / px
    img = prepared(os.path.join(ROOT, r.crop_file), r.knee, px, fov)
    edges = binarize(dexined_edges(model, img))
    s = (CROP_MM / CROP_PX) / mm_per_px
    tmpl = cv2.resize(tpl, (max(1, int(round(tpl.shape[1] * s))), max(1, int(round(tpl.shape[0] * s)))),
                      interpolation=cv2.INTER_AREA)
    roi = locate_roi(img, tmpl)
    trace = trace_femur_tibia(edges, roi, gap_mm / mm_per_px, True)
    regions = region_bounds(px, roi)
    m = compartment_minima(trace, regions, mm_per_px)
    fig, axes = plt.subplots(1, 4, figsize=(12.5, 3.4))
    axes[0].imshow(img, cmap="gray")
    axes[0].set_title("1. CLAHE (100 mm, 224 px)", fontsize=8)
    axes[1].imshow(~edges, cmap="gray")
    axes[1].set_title("2. DexiNed edges (threshold 100)", fontsize=8)
    axes[2].imshow(img, cmap="gray")
    axes[2].add_patch(plt.Rectangle((roi[0], roi[1]), roi[2] - roi[0], roi[3] - roi[1], fill=False, ec="yellow", lw=1))
    for x0, _ in regions[1:]:
        axes[2].plot([x0, x0], [roi[1], roi[3]], color="yellow", lw=0.5)
    axes[2].set_title("3. Template ROI and 8 regions", fontsize=8)
    axes[3].imshow(img, cmap="gray")
    axes[3].plot(trace.col, trace.femur_y, ".", ms=1.5, color="red")
    axes[3].plot(trace.col, trace.tibia_y, ".", ms=1.5, color="cyan")
    axes[3].set_title(f"4. Femur/tibia edges; medial min {m['medial_min_mm']:.2f} mm\n(expert {r.mcmjsw:.2f}, "
                      f"CNN {r.cnn:.2f} mm)", fontsize=8)
    for ax in axes:
        ax.set_xlim(roi[0] - 25, roi[2] + 25)
        ax.set_ylim(roi[3] + 25, roi[1] - 25)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_traditional.png"), dpi=130)
    plt.close(fig)

    # 3) one progressing knee at three visits
    em = pd.read_csv(os.path.join(P, "erken_measurements.csv")).set_index("knee_id")
    tk = pd.read_csv(os.path.join(P, "takip_measurements.csv")).set_index("knee_id")
    raw = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt"), sep="\t", skiprows=[1],
                      low_memory=False)
    raw = raw[raw.readprj.astype(str) == "16"].drop_duplicates(["src_subject_id", "side", "visit"])
    e12 = raw[raw.visit == "V01"].set_index(["src_subject_id", "side"]).mcmjsw
    c1 = pd.read_csv(visit_paths("V01")["crop_table"]).set_index("knee_id")
    c6 = pd.read_csv(visit_paths("V06")["crop_table"]).set_index("knee_id")
    k = sorted(set(tk[(tk.split == "test") & tk.event & tk.usable0 & tk.usable6].index)
               & set(em[em.usable1].index) & set(c1.index) & set(c6.index))[0]
    t, e = tk.loc[k], em.loc[k]
    vals = [("Baseline (V00)", lab.set_index("knee_id").crop_file[k], t.mjsw0, to_raw(t.cnn0_mcmjsw, t.impixsz0, t.spacing0)),
            ("12 months (V01)", c1.crop_file[k], e12.get((t.src_subject_id, t.side), np.nan),
             to_raw(e.cnn1_mcmjsw, e.impixsz1, e.spacing1)),
            ("48 months (V06)", c6.crop_file[k], t.mjsw48, to_raw(t.cnn6_mcmjsw, t.impixsz6, t.spacing6))]
    fig, axes = plt.subplots(1, 3, figsize=(9.5, 3.3))
    for ax, (name, f, ex, cn) in zip(axes, vals):
        show(ax, f, t.knee, f"{name}: expert {ex:.2f} mm, CNN {float(cn):.2f} mm")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_followup.png"), dpi=130)
    plt.close(fig)

    # 4) six-model disagreement: median and largest
    rp = pd.read_csv(os.path.join(P, "reliability_preds.csv"))
    rp = rp[(rp.visit == "V00") & (rp.split == "test")].merge(te[["knee_id", "mcmjsw", "crop_file", "knee"]], on="knee_id")
    rp["u"] = spread(rp[MODELS].to_numpy())
    rp = rp.sort_values(["u", "knee_id"]).reset_index(drop=True)
    picks = [("median disagreement", rp.iloc[len(rp) // 2]), ("largest disagreement", rp.iloc[-1])]
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 4.4))
    for ax, (name, r) in zip(axes, picks):
        preds = ", ".join(f"{r[c]:.2f}" for c in MODELS)
        show(ax, r.crop_file, r.knee, f"{name}: SD {r.u:.2f} mm\n6 models: {preds}\nexpert {r.mcmjsw:.2f} mm")
    fig.tight_layout()
    fig.subplots_adjust(top=0.84)
    fig.savefig(os.path.join(OUT, "fig_uncertainty.png"), dpi=130)
    plt.close(fig)
    print("wrote", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()


def charts():
    """English charts for the report (no images): teslim/rapor/figures/. Heat maps (X-rays) go to figures_xray/."""
    out = os.path.join(ROOT, "teslim/rapor/figures")
    os.makedirs(out, exist_ok=True)
    lab = pd.read_csv(os.path.join(P, "jsw_labels_v00.csv"))
    full = pd.read_csv(os.path.join(P, "part1_cnn_preds.csv"))
    full = full[full.source == "full"][["knee_id", "mcmjsw"]].rename(columns={"mcmjsw": "cnn"})
    tr = pd.read_csv(os.path.join(P, "part1_traditional_test_alg3.csv"))[["knee_id", "medial_min_mm"]]
    d = lab[(lab.split == "test") & (lab.mask_mcmjsw == 1)].merge(full, on="knee_id").merge(tr, on="knee_id").dropna(subset=["mcmjsw", "cnn", "medial_min_mm"])
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2), sharex=True, sharey=True)
    for ax, col, name in ((axes[0], "cnn", "CNN"), (axes[1], "medial_min_mm", "Paper's method (re-implemented)")):
        ax.scatter(d.mcmjsw, d[col], s=5, alpha=0.4)
        ax.plot([0, 9], [0, 9], color="#c33", lw=0.8, ls="--")
        ax.set(title=f"{name}, n={len(d)}", xlabel="Expert medial min JSW (mm)", ylabel="Method (mm)", xlim=(0, 9), ylim=(0, 9))
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_part1_scatter.png"), dpi=130)
    plt.close(fig)

    t = pd.read_csv(os.path.join(P, "takip_measurements.csv"))
    t = t[t.split.isin(["val", "test"]) & t.usable0 & t.usable6].copy()
    t["d_cnn"] = to_raw(t.cnn6_mcmjsw, t.impixsz6, t.spacing6) - to_raw(t.cnn0_mcmjsw, t.impixsz0, t.spacing0)
    t["d_trad"] = to_raw(t.trad6_med_alg3, t.impixsz6, t.spacing6) - to_raw(t.trad0_med_alg3, t.impixsz0, t.spacing0)
    t = t.dropna(subset=["d_cnn", "d_trad", "delta_mm"])
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2), sharex=True, sharey=True)
    for ax, col, name in ((axes[0], "d_cnn", "CNN"), (axes[1], "d_trad", "Paper's method (re-implemented)")):
        ax.scatter(t.delta_mm, t[col], s=5, alpha=0.4)
        ax.plot([-5, 3], [-5, 3], color="#c33", lw=0.8, ls="--")
        ax.set(title=f"{name}, n={len(t)}", xlabel="Expert 4-year change (mm)", ylabel="Method 4-year change (mm)",
               xlim=(-5, 3), ylim=(-5, 3))
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_change_scatter.png"), dpi=130)
    plt.close(fig)

    from kneeoa.reliability import flag_threshold, risk_coverage
    rp = pd.read_csv(os.path.join(P, "reliability_preds.csv"))
    rp = rp[rp.visit == "V00"].merge(lab[lab.mask_mcmjsw == 1][["knee_id", "mcmjsw"]], on="knee_id")
    rp["u"], rp["e"] = spread(rp[MODELS].to_numpy()), (rp.m_full - rp.mcmjsw).abs()
    test = rp[rp.split == "test"]
    tau = flag_threshold(rp[rp.split == "val"].u)
    rc = risk_coverage(test.u, test.e, [0, 0.01, 0.02, 0.05, 0.10, 0.20])
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.9))
    axes[0].scatter(test.u, test.e, s=5, alpha=0.4)
    axes[0].axvline(tau, color="#c33", ls="--", lw=1, label=f"threshold {tau:.2f} mm (val 95th pct.)")
    axes[0].set(xlabel="Disagreement of 6 models, SD (mm)", ylabel="CNN error (mm)", title="Uncertainty vs error (test)")
    axes[0].legend(fontsize=7)
    axes[1].plot(100 * rc.fraction_referred, rc.mae_kept, marker="o")
    axes[1].set(xlabel="Most uncertain knees sent to an expert (%)", ylabel="MAE of the other knees (mm)",
                title="Risk-coverage (test)")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_uncertainty_charts.png"), dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    ax.bar(["most narrowing\nin year 1", "middle", "least narrowing /\nwidening in year 1"], [19.3, 13.2, 25.0],
           color=["#4c72b0", "#999999", "#dd8452"])
    ax.set(ylabel="Knees progressing 12-48 months (%)", title="The shared 12-month image trap (test, CNN thirds)", ylim=(0, 29))
    for i, v in enumerate([19.3, 13.2, 25.0]):
        ax.text(i, v + 0.4, f"{v:.1f}%", ha="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "fig_trap.png"), dpi=130)
    plt.close(fig)

    import importlib.util
    spec = importlib.util.spec_from_file_location("isi", os.path.join(ROOT, "scripts/33_isi_haritalari.py"))
    isi = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(isi)
    from kneeoa.jsw_model import KneeCropDataset, load_trained
    kl = pd.read_csv(os.path.join(P, "knee_labels_v00.csv"))[["knee_id", "xrkl"]]
    t2 = lab[(lab.split == "test") & (lab.mask_mcmjsw == 1)].merge(kl, on="knee_id").merge(full, on="knee_id")
    t2["err"] = (t2.cnn - t2.mcmjsw).abs()
    t2 = t2.sort_values("knee_id")
    pick = pd.concat([t2[t2.xrkl == g].head(1).assign(why=f"KL {g}") for g in range(5)]
                     + [t2.nlargest(2, "err").assign(why="large error")])
    model = load_trained("full")
    ds = KneeCropDataset(pick[["knee_id", "crop_file", "knee"]].reset_index(drop=True))
    dev = next(model.parameters()).device
    fig, axes = plt.subplots(1, len(pick), figsize=(2.3 * len(pick), 2.9))
    for ax, i, r in zip(axes, range(len(pick)), pick.itertuples()):
        x, _, _ = ds[i]
        cam = isi.gradcam(model, x[None].to(dev))
        ax.imshow(x[0].numpy() * 0.229 + 0.485, cmap="gray")
        ax.imshow(cam, cmap="jet", alpha=0.35)
        ax.set_title(f"{r.why}: expert {r.mcmjsw:.2f}\nCNN {r.cnn:.2f} mm", fontsize=7)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_heatmaps.png"), dpi=130)
    plt.close(fig)
    print("charts:", sorted(os.listdir(out)))


if __name__ == "__main__":
    charts()
