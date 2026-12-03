"""KL/JSN comparison, measurements (pre-registered: docs/design/2026-11-02-ek-analizler-tasarim.md, section C).

  - CNN: the Part 1 full model (no retraining) on every usable V00 knee with an expert KL grade: 17 mm predictions
    and the 512-d embedding (input of the KL classifier in scripts/32).
  - Traditional (the paper's pipeline as re-implemented): chosen Part 1 configuration (100 mm / 224 px, Algorithm 3
    rule on), references from train KL 0 knees, on every test knee with a KL grade: medial/lateral minimum JSW and
    the number of intercondylar osteophytes (Algorithm 6, kneeoa.traditional.kl).

Outputs: data/processed/kl_cnn_features.npz (knee_id, preds, embed), data/processed/kl_traditional_test.csv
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
from kneeoa.jsw_model import load_trained, predict  # noqa: E402
from kneeoa.traditional.dexined import load_dexined  # noqa: E402
from kneeoa.traditional.edges import compartment_minima  # noqa: E402
from kneeoa.traditional.kl import intercondylar_osteophytes  # noqa: E402
from kneeoa.traditional.pipeline import reference_from_train, trace_traditional  # noqa: E402

FOV, PX = 100, 224
WEIGHTS = os.path.join(ROOT, "data/models/dexined/DexiNed_BIPED_10.pth")
P = os.path.join(ROOT, "data/processed")


def main():
    k = pd.read_csv(os.path.join(P, "knee_labels_v00.csv"))
    k = k[k.xrkl.notna()].merge(pd.read_csv(os.path.join(P, "splits_v00.csv"))[["src_subject_id", "split"]],
                                on="src_subject_id", how="inner")
    c = pd.read_csv(os.path.join(P, "knee_crops_v00.csv"))[["knee_id", "crop_file", "crop_usable"]]
    k = k.merge(c, on="knee_id", how="inner")
    k = k[k.crop_usable.fillna(False).astype(bool)].reset_index(drop=True)
    print(f"usable KL knees: {len(k)}", k.split.value_counts().to_dict(), flush=True)

    t0 = time.time()
    preds, embed = predict(load_trained("full"), k[["knee_id", "crop_file", "knee"]])
    np.savez(os.path.join(P, "kl_cnn_features.npz"), knee_id=preds.knee_id.to_numpy().astype(str),
             preds=preds[TARGETS].to_numpy(np.float32), embed=np.asarray(embed, np.float32))
    print(f"CNN full model: {len(preds)} knees ({time.time() - t0:.0f} s)", flush=True)

    lab = pd.read_csv(os.path.join(P, "jsw_labels_v00.csv"))
    kl = pd.read_csv(os.path.join(P, "knee_labels_v00.csv"))[["knee_id", "xrkl"]]
    gap_mm, tpl = reference_from_train(lab[lab.mask_mcmjsw == 1].merge(kl, on="knee_id", how="left"))
    model = load_dexined(WEIGHTS, "mps" if torch.backends.mps.is_available() else "cpu")
    test = k[k.split == "test"]
    recs, t0 = [], time.time()
    for n, r in enumerate(test.itertuples(), 1):
        trace, regions, _, mm_per_px = trace_traditional(os.path.join(ROOT, r.crop_file), r.knee, PX, model, tpl, gap_mm,
                                                         FOV, True)
        m = compartment_minima(trace, regions, mm_per_px)
        r45 = trace.col.between(regions[3][0], regions[4][1] - 1)
        recs.append({"knee_id": r.knee_id, "medial_min_mm": m["medial_min_mm"], "lateral_min_mm": m["lateral_min_mm"],
                     "n_r45_cols": int(r45.sum()),
                     "n_osteophytes": intercondylar_osteophytes(trace, regions, gap_mm / mm_per_px)})
        if n % 250 == 0:
            print(f"  traditional {n}/{len(test)} ({time.time() - t0:.0f} s)", flush=True)
    out = pd.DataFrame(recs)
    out.to_csv(os.path.join(P, "kl_traditional_test.csv"), index=False)
    print(f"traditional: {len(out)} test knees; medial measured {int(out.medial_min_mm.notna().sum())}; "
          f"r4-r5 traced in {int((out.n_r45_cols > 0).sum())}; gap benchmark {gap_mm:.3f} mm")


if __name__ == "__main__":
    main()
