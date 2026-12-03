"""Early-progression (erken) experiment, measurements: the Part 1 CNN and the paper's traditional pipeline at V01.

Design: docs/design/2026-11-01-erken-ilerleme-tasarim.md (pre-registered). No expert value is used before the
label-free gate below; nothing is tuned on V01.
  - CNN: every knee is measured at V01 by the model that measured it at V00 (train knees: their own fold model,
    val/test knees: the full model). V00 predictions come from data/processed/part1_cnn_preds.csv.
  - Traditional: chosen Part 1 configuration (100 mm / 224 px), references from train KL 0 V00 knees, Algorithm 3
    rule on (farther_tibia=True), V01 only; the V00 measurement is takip_measurements.csv's trad0_med_alg3.
  - Scale inputs for the raw-scale conversion: impixsz (project 16, per visit) and the crop's DICOM spacing; the
    V01 impixsz / spacing ratio is printed per manufacturer (design section 6).
  - Gate (label-free): median |cnn1 - cnn0| of medial mcmjsw per V01 manufacturer must be <= GATE_MM.

Output: data/processed/erken_measurements.csv, one row per Part 2 cohort knee.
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
from kneeoa.takip import model_sources  # noqa: E402
from kneeoa.traditional.dexined import load_dexined  # noqa: E402
from kneeoa.traditional.pipeline import measure_jsw_traditional, reference_from_train  # noqa: E402
from kneeoa.visits import visit_paths  # noqa: E402

FOV, PX = 100, 224
GATE_MM = 1.0
WEIGHTS = os.path.join(ROOT, "data/models/dexined/DexiNed_BIPED_10.pth")
OUT = os.path.join(ROOT, "data/processed/erken_measurements.csv")


def crop_table(visit):
    p = visit_paths(visit)
    t = pd.read_csv(p["crop_table"], dtype={"accession_number": str})
    img = pd.read_csv(p["images"], dtype={"accession_number": str})[["accession_number", "manufacturer", "modality"]]
    t = t.merge(img.drop_duplicates("accession_number"), on="accession_number", how="left")
    t["manufacturer"] = t.manufacturer.fillna("unknown")
    return t.set_index("knee_id")


def main():
    cohort = pd.read_csv(os.path.join(ROOT, "data/processed/part2_cohort.csv"))
    lab = pd.read_csv(os.path.join(ROOT, "data/processed/jsw_labels_v00.csv"))
    kl = pd.read_csv(os.path.join(ROOT, "data/processed/knee_labels_v00.csv"))[["knee_id", "xrkl"]]
    tk = pd.read_csv(os.path.join(ROOT, "data/processed/takip_measurements.csv")).set_index("knee_id")
    c0, c1 = crop_table("V00"), crop_table("V01")
    raw = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt"), sep="\t",
                      skiprows=[1], low_memory=False)
    raw = raw[raw.readprj.astype(str) == "16"].drop_duplicates(["src_subject_id", "side", "visit"])
    pix = raw.set_index(["src_subject_id", "side", "visit"])

    d = cohort.set_index("knee_id")
    d["side"] = c0.side.reindex(d.index)
    d["knee"] = c0.knee.reindex(d.index)
    # c1 has a row only for knees whose patient has a V01 image; a missing crop row is "not usable"
    for v, c in (("0", c0), ("1", c1)):
        d[f"spacing{v}"] = c.native_spacing_mm.reindex(d.index)
        d[f"usable{v}"] = c.crop_usable.reindex(d.index).fillna(False).astype(bool)
        d[f"crop{v}"] = c.crop_file.reindex(d.index)
    d["manufacturer1"] = c1.manufacturer.reindex(d.index)
    d["modality1"] = c1.modality.reindex(d.index)
    key = list(zip(d.src_subject_id, d.side))
    d["impixsz0"] = [pix.impixsz.get((s, k, "V00"), np.nan) for s, k in key]
    d["impixsz1"] = [pix.impixsz.get((s, k, "V01"), np.nan) for s, k in key]

    preds0 = pd.read_csv(os.path.join(ROOT, "data/processed/part1_cnn_preds.csv"))
    d["source"] = model_sources(preds0, d.index).values
    bad = ((d.split == "train") != d.source.str.startswith("fold")) | ((d.split != "train") & (d.source != "full"))
    if bad.any():
        raise SystemExit(f"{int(bad.sum())} knees would be measured by a model that saw them in training")
    p0 = preds0.set_index("knee_id").reindex(d.index)
    for t in TARGETS:
        d[f"cnn0_{t}"] = p0[t]

    # CNN at V01, same model per knee
    out = []
    for src, g in d[d.usable1].groupby("source"):
        t0 = time.time()
        rows = pd.DataFrame({"knee_id": g.index, "crop_file": g.crop1.values, "knee": g.knee.values})
        p, _ = predict(load_trained(src), rows)
        out.append(p)
        print(f"CNN V01 {src}: {len(rows)} knees ({time.time() - t0:.0f} s)", flush=True)
    p1 = pd.concat(out).set_index("knee_id").reindex(d.index)
    for t in TARGETS:
        d[f"cnn1_{t}"] = p1[t]

    gate = (d.cnn1_mcmjsw - d.cnn0_mcmjsw).abs().groupby(d.manufacturer1).median()
    print("gate, median |cnn1 - cnn0| mcmjsw (crop scale, mm) by V01 manufacturer:")
    print(gate.round(3).to_string(), flush=True)
    if (gate > GATE_MM).any():
        raise SystemExit(f"gate failed: {list(gate[gate > GATE_MM].index)}; check side layout and crops first")
    ratio = (d.impixsz1 / d.spacing1).groupby(d.manufacturer1).median()
    print("V01 impixsz / spacing, median by manufacturer:")
    print(ratio.round(4).to_string(), flush=True)

    # traditional pipeline at V01 (Algorithm 3 rule on); V00 from the follow-up experiment
    lk = lab[lab.mask_mcmjsw == 1].merge(kl, on="knee_id", how="left")
    gap_mm, tpl = reference_from_train(lk)
    model = load_dexined(WEIGHTS, "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"traditional: gap benchmark {gap_mm:.3f} mm", flush=True)
    d["trad0_med_alg3"] = tk.trad0_med_alg3.reindex(d.index)
    both = d[d.usable0 & d.usable1]
    recs, t0 = {}, time.time()
    for n, (k, r) in enumerate(both.iterrows(), 1):
        m = measure_jsw_traditional(os.path.join(ROOT, r.crop1), r.knee, PX, model, tpl, gap_mm, FOV, True)
        recs[k] = m["medial_min_mm"]
        if n % 500 == 0:
            print(f"  traditional {n}/{len(both)} ({time.time() - t0:.0f} s)", flush=True)
    d["trad1_med_alg3"] = pd.Series(recs, dtype=float).reindex(d.index)

    cols = (["src_subject_id", "split", "source", "side", "knee", "impixsz0", "spacing0", "impixsz1", "spacing1",
             "manufacturer1", "modality1", "usable0", "usable1"]
            + [f"cnn{v}_{t}" for v in ("0", "1") for t in TARGETS]
            + ["trad0_med_alg3", "trad1_med_alg3", "mjsw0", "mjsw48"])
    d[cols].rename_axis("knee_id").reset_index().to_csv(OUT, index=False)
    print(f"wrote {OUT}: {len(d)} knees; V01 crop usable {int(d.usable1.sum())}; usable at both visits "
          f"{len(both)}; CNN both {int((d.cnn0_mcmjsw.notna() & d.cnn1_mcmjsw.notna()).sum())}; traditional both "
          f"{int((d.trad0_med_alg3.notna() & d.trad1_med_alg3.notna()).sum())}")
    print("missing scale inputs (usable at both visits):",
          int(both[["impixsz0", "spacing0", "impixsz1", "spacing1"]].isna().any(axis=1).sum()))
    print("done")


if __name__ == "__main__":
    main()
