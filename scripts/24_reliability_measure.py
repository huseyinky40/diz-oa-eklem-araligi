"""Uncertainty score, measurements: every Part 1 model (full, fold0..4) measures the val and test knees.

Design (pre-registered): docs/design/2026-11-01-guvenilirlik-skoru-tasarim.md. Only val/test knees: none of the six
models learned from them. V00: every val/test knee with a usable crop (jsw_labels_v00.csv). V06: the val/test knees
of the follow-up cohort with a usable 48-month crop. Images are loaded once and shared by the six models.

Output: data/processed/reliability_preds.csv (knee_id, src_subject_id, split, visit, m_full, m_fold0..m_fold4;
medial minimum JSW, crop scale, mm)
"""
import os
import sys
import time

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.jsw_model import load_resized, load_trained, predict  # noqa: E402
from kneeoa.visits import visit_paths  # noqa: E402

MODELS = ["full"] + [f"fold{k}" for k in range(5)]
OUT = os.path.join(ROOT, "data/processed/reliability_preds.csv")


def main():
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    v0 = lab[lab.split.isin(["val", "test"])][["knee_id", "src_subject_id", "split", "crop_file", "knee"]]
    tk = pd.read_csv(os.path.join(ROOT, "data/processed/takip_measurements.csv"))
    tk = tk[tk.split.isin(["val", "test"]) & tk.usable6]
    c6 = pd.read_csv(visit_paths("V06")["crop_table"]).set_index("knee_id")
    v6 = tk[["knee_id", "src_subject_id", "split", "knee"]].assign(crop_file=c6.crop_file.reindex(tk.knee_id).values)
    out = []
    for visit, rows in (("V00", v0), ("V06", v6)):
        rows = rows.reset_index(drop=True)
        t0 = time.time()
        images = load_resized(rows)
        res = rows[["knee_id", "src_subject_id", "split"]].assign(visit=visit)
        for m in MODELS:
            p, _ = predict(load_trained(m), rows, images)
            res[f"m_{m}"] = p.mcmjsw.values
        out.append(res)
        print(f"{visit}: {len(rows)} knees x {len(MODELS)} models ({time.time() - t0:.0f} s)", flush=True)
    pd.concat(out).to_csv(OUT, index=False)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
