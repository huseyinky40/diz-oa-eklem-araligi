"""Follow-up (takip) experiment, measurements: the Part 1 CNN and the paper's traditional pipeline at V00 and V06.

Design: docs/design/2026-11-01-takip-deneyi-tasarim.md (pre-registered). No expert value is used before the
label-free gate below; nothing is tuned on V06.
  - CNN: every knee is measured at V06 by the model that measured it at V00 (train knees: their own fold model,
    val/test knees: the full model). V00 predictions come from data/processed/part1_cnn_preds.csv.
  - Traditional: chosen Part 1 configuration (100 mm / 224 px), references from train KL 0 V00 knees, both rules
    (farther_tibia True = primary "alg3", False = "v2"), both visits.
  - Scale inputs for the raw-scale conversion: impixsz (project 16, per visit) and the crop's DICOM spacing.
  - Gate (label-free): median |cnn6 - cnn0| of medial mcmjsw per V06 manufacturer must be <= GATE_MM.

Output: data/processed/takip_measurements.csv, one row per Part 2 cohort knee.
"""
import os
import sys
import time

import numpy as np
import pandas as pd
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.jsw_labels import LATERAL, TARGETS  # noqa: E402
from kneeoa.jsw_model import load_trained, predict  # noqa: E402
from kneeoa.takip import model_sources  # noqa: E402
from kneeoa.traditional.dexined import load_dexined  # noqa: E402
from kneeoa.traditional.pipeline import measure_jsw_traditional, reference_from_train  # noqa: E402
from kneeoa.visits import visit_paths  # noqa: E402

FOV, PX = 100, 224
GATE_MM = 1.0
WEIGHTS = os.path.join(ROOT, "data/models/dexined/DexiNed_BIPED_10.pth")
OUT = os.path.join(ROOT, "data/processed/takip_measurements.csv")
RULES = {"alg3": True, "v2": False}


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
    c0, c6 = crop_table("V00"), crop_table("V06")
    raw = pd.read_csv(os.path.join(ROOT, "data/raw/OAIKneeClinical2026/oai_kxrquantjsw01.txt"), sep="\t",
                      skiprows=[1], low_memory=False)
    raw = raw[raw.readprj.astype(str) == "16"].drop_duplicates(["src_subject_id", "side", "visit"])
    pix = raw.set_index(["src_subject_id", "side", "visit"])

    d = cohort.merge(kl, on="knee_id", how="left").set_index("knee_id")
    d["side"] = c0.side.reindex(d.index)
    d["knee"] = c0.knee.reindex(d.index)
    for v, c in (("0", c0), ("6", c6)):
        d[f"spacing{v}"] = c.native_spacing_mm.reindex(d.index)
        d[f"usable{v}"] = c.crop_usable.reindex(d.index).fillna(False).astype(bool)
        d[f"manufacturer{v}"] = c.manufacturer.reindex(d.index)
        d[f"crop{v}"] = c.crop_file.reindex(d.index)
    d["modality6"] = c6.modality.reindex(d.index)
    key = list(zip(d.src_subject_id, d.side))
    d["impixsz0"] = [pix.impixsz.get((s, k, "V00"), np.nan) for s, k in key]
    d["impixsz6"] = [pix.impixsz.get((s, k, "V06"), np.nan) for s, k in key]
    d["incstps0"] = [pix.incstps.get((s, k, "V00"), np.nan) for s, k in key]

    preds0 = pd.read_csv(os.path.join(ROOT, "data/processed/part1_cnn_preds.csv"))
    d["source"] = model_sources(preds0, d.index).values
    bad = ((d.split == "train") != d.source.str.startswith("fold")) | ((d.split != "train") & (d.source != "full"))
    if bad.any():
        raise SystemExit(f"{int(bad.sum())} knees would be measured by a model that saw them in training")
    p0 = preds0.set_index("knee_id").reindex(d.index)
    for t in TARGETS:
        d[f"cnn0_{t}"] = p0[t]
    d["cnn0_lat_min"] = p0[LATERAL].min(axis=1)

    # CNN at V06, same model per knee
    out = []
    for src, g in d[d.usable6].groupby("source"):
        t0 = time.time()
        rows = pd.DataFrame({"knee_id": g.index, "crop_file": g.crop6.values, "knee": g.knee.values})
        p, _ = predict(load_trained(src), rows)
        out.append(p)
        print(f"CNN V06 {src}: {len(rows)} knees ({time.time() - t0:.0f} s)", flush=True)
    p6 = pd.concat(out).set_index("knee_id").reindex(d.index)
    for t in TARGETS:
        d[f"cnn6_{t}"] = p6[t]
    d["cnn6_lat_min"] = p6[LATERAL].min(axis=1)

    gate = (d.cnn6_mcmjsw - d.cnn0_mcmjsw).abs().groupby(d.manufacturer6).median()
    print("gate, median |cnn6 - cnn0| mcmjsw (crop scale, mm) by V06 manufacturer:")
    print(gate.round(3).to_string(), flush=True)
    if (gate > GATE_MM).any():
        raise SystemExit(f"gate failed: {list(gate[gate > GATE_MM].index)}; check side layout and crops first")

    # traditional pipeline, both visits, both rules
    lk = lab[lab.mask_mcmjsw == 1].merge(kl, on="knee_id", how="left")
    gap_mm, tpl = reference_from_train(lk)
    model = load_dexined(WEIGHTS, "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"traditional: gap benchmark {gap_mm:.3f} mm", flush=True)
    both = d[d.usable0 & d.usable6]
    recs, t0 = {}, time.time()
    for n, (k, r) in enumerate(both.iterrows(), 1):
        rec = {}
        for v in ("0", "6"):
            f = os.path.join(ROOT, r[f"crop{v}"])
            for rule, farther in RULES.items():
                m = measure_jsw_traditional(f, r.knee, PX, model, tpl, gap_mm, FOV, farther)
                rec[f"trad{v}_med_{rule}"], rec[f"trad{v}_lat_{rule}"] = m["medial_min_mm"], m["lateral_min_mm"]
        recs[k] = rec
        if n % 500 == 0:
            print(f"  traditional {n}/{len(both)} ({time.time() - t0:.0f} s)", flush=True)
    d = d.join(pd.DataFrame.from_dict(recs, orient="index"))

    cols = (["src_subject_id", "split", "source", "side", "knee", "impixsz0", "spacing0", "impixsz6", "spacing6",
             "manufacturer0", "manufacturer6", "modality6", "usable0", "usable6"]
            + [f"cnn{v}_{t}" for v in ("0", "6") for t in TARGETS + ["lat_min"]]
            + [f"trad{v}_{s}_{rule}" for v in ("0", "6") for s in ("med", "lat") for rule in RULES]
            + ["mjsw0", "mjsw48", "delta_mm", "event", "xrkl", "incstps0"])
    d[cols].reset_index().rename(columns={"index": "knee_id"}).to_csv(OUT, index=False)
    print(f"wrote {OUT}: {len(d)} knees; usable at both visits {int((d.usable0 & d.usable6).sum())}; "
          f"CNN both {int((d.cnn0_mcmjsw.notna() & d.cnn6_mcmjsw.notna()).sum())}; traditional alg3 both "
          f"{int((d.trad0_med_alg3.notna() & d.trad6_med_alg3.notna()).sum())}; v2 both "
          f"{int((d.trad0_med_v2.notna() & d.trad6_med_v2.notna()).sum())}")
    print("missing scale inputs:", int(d[["impixsz0", "spacing0", "impixsz6", "spacing6"]].isna().any(axis=1).sum()))
    print("done")


if __name__ == "__main__":
    main()
