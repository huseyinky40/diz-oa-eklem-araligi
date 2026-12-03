"""Leave-one-site-out training (pre-registered: docs/design/2026-11-02-merkez-disi-dogrulama-tasarim.md).

For each OAI clinical site s (A-E): a Part 1 CNN trained on the Part 1 train knees of the other four sites and
early-stopped on their val knees, with the Part 1 settings (kneeoa.jsw_model.DEFAULTS); site s never enters training
or model selection. Each model then measures every labelled V00 knee. A model whose .pt exists is loaded instead of
retrained, and an interrupted model resumes from its per-epoch checkpoint (safe restart). Part 1 models are untouched.

Outputs: data/models/jsw_cnn_loco/site_<s>.pt (+ _history.csv), data/processed/loco_preds.csv
"""
import os
import sys
import time

import numpy as np
import pandas as pd
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.jsw_labels import TARGETS  # noqa: E402
from kneeoa.jsw_model import DEFAULTS, JSWRegressor, fit, get_device, load_resized, predict  # noqa: E402

MODELS = os.path.join(ROOT, "data/models/jsw_cnn_loco")
SITES = ["A", "B", "C", "D", "E"]


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def train_or_load(name, tr, va, images, idx):
    path = os.path.join(MODELS, f"{name}.pt")
    if os.path.exists(path):
        ck = torch.load(path, map_location="cpu", weights_only=True)
        model = JSWRegressor(len(TARGETS), pretrained=False)
        model.load_state_dict(ck["state_dict"])
        log(f"{name}: loaded existing model (best epoch {ck['best_epoch']})")
        return model.to(get_device())
    log(f"{name}: training on {len(tr)} knees, early stopping on {len(va)} val knees")
    model, hist = fit(tr, va, DEFAULTS, images[idx[tr.index]], images[idx[va.index]],
                      log=lambda m: log(f"{name} {m}"), ckpt=os.path.join(MODELS, f"{name}_last.pt"))
    best = int(hist.loc[hist.best, "epoch"].iloc[0])
    torch.save({"state_dict": model.state_dict(), "cfg": DEFAULTS, "best_epoch": best,
                "train_knees": tr.knee_id.tolist()}, path)
    hist.to_csv(os.path.join(MODELS, f"{name}_history.csv"), index=False)
    return model


def main():
    os.makedirs(MODELS, exist_ok=True)
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    site = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_enrollee01.txt"), sep="\t", skiprows=[1],
                       low_memory=False, usecols=["src_subject_id", "site"]).drop_duplicates("src_subject_id")
    lab["site"] = lab.src_subject_id.map(site.set_index("src_subject_id").site)
    if lab.site.isna().any():
        raise SystemExit(f"{int(lab.site.isna().sum())} knees without a site")
    labelled = lab[[f"mask_{t}" for t in TARGETS]].sum(axis=1) > 0
    log(f"loading {len(lab)} crops at {DEFAULTS['size']} px")
    images = load_resized(lab, DEFAULTS["size"])
    idx = pd.Series(np.arange(len(lab)), index=lab.index)

    out = []
    for s in SITES:
        tr = lab[(lab.split == "train") & labelled & (lab.site != s)]
        va = lab[(lab.split == "val") & labelled & (lab.site != s)]
        if (tr.site == s).any() or (va.site == s).any():
            raise SystemExit(f"site {s} leaked into its own model")
        model = train_or_load(f"site_{s}", tr, va, images, idx)
        p, _ = predict(model, lab, images)
        out.append(p.assign(model_site=s))
        log(f"site_{s}: measured {len(p)} knees")
    preds = pd.concat(out, ignore_index=True).merge(lab[["knee_id", "src_subject_id", "split", "site"]], on="knee_id")
    preds["unseen"] = preds.site == preds.model_site
    preds.to_csv(os.path.join(ROOT, "data/processed/loco_preds.csv"), index=False)
    log(f"wrote loco_preds.csv: {len(preds)} rows")


if __name__ == "__main__":
    main()
