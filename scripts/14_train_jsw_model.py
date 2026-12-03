"""Part 1 CNN: train the mm JSW regressor (full model + 5-fold cross-fitting on train subjects).

full    : trained on train, early-stopped on val; predicts val and test (test: predictions only, no metric).
fold0..4: each trained on 4/5 of the train subjects (early-stopped on val); predicts only its own fold,
          so every train knee's prediction comes from a model that never saw that knee.
A model whose .pt already exists is loaded instead of retrained, and an interrupted model resumes
from its per-epoch checkpoint <name>_last.pt (safe restart).

Outputs: data/models/jsw_cnn/{full,fold0..4}.pt (+ _history.csv), data/processed/part1_cnn_preds.csv,
         data/processed/part1_cnn_embed.npz, reports/part1_training.md, reports/part1_training_curves.png
"""
import os
import sys
import time

import matplotlib
import numpy as np
import pandas as pd
import torch

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.jsw_labels import LATERAL, TARGETS  # noqa: E402
from kneeoa.jsw_model import DEFAULTS, JSWRegressor, fit, get_device, load_resized, predict, save_embeddings  # noqa: E402
from kneeoa.splits import subject_folds  # noqa: E402

MODELS = os.path.join(ROOT, "data/models/jsw_cnn")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def train_or_load(name, tr, va, images, idx):
    path = os.path.join(MODELS, f"{name}.pt")
    if os.path.exists(path):
        ck = torch.load(path, map_location="cpu", weights_only=True)
        model = JSWRegressor(len(TARGETS), pretrained=False)
        model.load_state_dict(ck["state_dict"])
        log(f"{name}: loaded existing model (best epoch {ck['best_epoch']})")
        return model.to(get_device()), pd.read_csv(os.path.join(MODELS, f"{name}_history.csv"))
    log(f"{name}: training on {len(tr)} knees, early stopping on {len(va)} val knees")
    model, hist = fit(tr, va, DEFAULTS, images[idx[tr.index]], images[idx[va.index]],
                      log=lambda m: log(f"{name} {m}"), ckpt=os.path.join(MODELS, f"{name}_last.pt"))
    best = int(hist.loc[hist.best, "epoch"].iloc[0])
    torch.save({"state_dict": model.state_dict(), "cfg": DEFAULTS, "best_epoch": best,
                "train_knees": tr.knee_id.tolist()}, path)
    hist.to_csv(os.path.join(MODELS, f"{name}_history.csv"), index=False)
    return model, hist


def main():
    os.makedirs(MODELS, exist_ok=True)
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    labelled = lab[[f"mask_{t}" for t in TARGETS]].sum(axis=1) > 0
    log(f"loading {len(lab)} crops at {DEFAULTS['size']} px")
    images = load_resized(lab, DEFAULTS["size"])
    idx = pd.Series(np.arange(len(lab)), index=lab.index)

    tr = lab[(lab.split == "train") & labelled]
    va = lab[(lab.split == "val") & labelled]
    out_preds, out_emb, hists = [], [], {}

    model, hists["full"] = train_or_load("full", tr, va, images, idx)
    ev = lab[lab.split.isin(["val", "test"])]
    p, e = predict(model, ev, images[idx[ev.index]])
    out_preds.append(p.assign(split=ev.split.values, source="full"))
    out_emb.append((ev.knee_id.values, e))

    folds = subject_folds(lab.loc[lab.split == "train", "src_subject_id"], k=5, seed=2026)
    fold_of = lab.src_subject_id.map(folds)
    for f in range(5):
        name = f"fold{f}"
        fit_rows = tr[fold_of[tr.index] != f]
        model, hists[name] = train_or_load(name, fit_rows, va, images, idx)
        own = lab[(lab.split == "train") & (fold_of == f)]
        p, e = predict(model, own, images[idx[own.index]])
        out_preds.append(p.assign(split="train", source=name))
        out_emb.append((own.knee_id.values, e))

    preds = pd.concat(out_preds, ignore_index=True)
    preds["lateral_min_pred"] = preds[LATERAL].min(axis=1)
    preds = preds[["knee_id", "split", "source"] + TARGETS + ["lateral_min_pred"]]
    preds.to_csv(os.path.join(ROOT, "data/processed/part1_cnn_preds.csv"), index=False)
    save_embeddings(os.path.join(ROOT, "data/processed/part1_cnn_embed.npz"),
                    np.concatenate([k for k, _ in out_emb]), np.concatenate([e for _, e in out_emb]), preds.source.values)

    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for name, h in hists.items():
        ax[0].plot(h.epoch, h.train_loss, label=name)
        ax[1].plot(h.epoch, h.val_mae_mcmjsw, label=name)
    ax[0].set(title="Train loss (masked smooth-L1, standardized)", xlabel="epoch")
    ax[1].set(title="Val mcmjsw MAE (mm)", xlabel="epoch")
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "reports/part1_training_curves.png"), dpi=120)

    L = ["# Parça 1 — CNN eğitimi\n",
         "_`scripts/14_train_jsw_model.py` ile üretildi. Test kümesi için yalnızca tahmin üretildi; metrik yok._\n",
         f"- Model: ResNet-34 (ImageNet) + Linear(512, 17); girdi {DEFAULTS['size']} px "
         f"({140 / DEFAULTS['size']:.3f} mm/px), yönlendirilmiş kırpıntı, yatay aynalama yok.",
         f"- AdamW lr {DEFAULTS['lr']}, ağırlık çürümesi {DEFAULTS['wd']}, batch {DEFAULTS['batch']}, en fazla "
         f"{DEFAULTS['epochs']} epok, val `mcmjsw` MAE'si {DEFAULTS['patience']} epok iyileşmezse durma.",
         f"- Eğitim dizileri (en az bir hedefi olan): {len(tr)}; val: {len(va)}.",
         "- `full` val/test dizilerini; `fold0..4` yalnızca kendi kat dizilerini tahmin eder (çapraz üretim).\n",
         "| Model | Eğitim dizisi | Koşulan epok | Seçilen epok | Val `mcmjsw` MAE (mm) |", "|---|---|---|---|---|"]
    for name, h in hists.items():
        n_fit = len(tr) if name == "full" else int((fold_of[tr.index] != int(name[-1])).sum())
        b = h.loc[h.val_mae_mcmjsw.idxmin()]
        L.append(f"| {name} | {n_fit} | {int(h.epoch.max())} | {int(b.epoch)} | {b.val_mae_mcmjsw:.3f} |")
    L += ["", "![Eğitim eğrileri](part1_training_curves.png)\n"]
    with open(os.path.join(ROOT, "reports/part1_training.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    log("done")


if __name__ == "__main__":
    main()
