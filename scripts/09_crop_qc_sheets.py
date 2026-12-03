"""Contact sheets for visual QC of the knee crops.

Review sets:
  random  : a random sample of crops without automatic flags (estimates the overall error rate)
  flagged : every crop with an automatic flag (pad / low joint score / knees at different heights)
  extra   : optional list of knee_ids (CSV with a knee_id column), e.g. knees whose crop moved between versions
Each tile shows the crop thumbnail with short ticks at mid-height on both edges: a correct crop has the
tibiofemoral joint line close to those ticks.

Usage: .venv/bin/python scripts/09_crop_qc_sheets.py [n_random] [seed] [extra.csv] [--visit V00|V01|V06]
  With a follow-up visit (V01, V06) the random set is PER_MANUFACTURER crops per scanner manufacturer (new devices at 48 months
  would be thinly represented in a plain random sample); n_random is then ignored.
Output: reports/crop_qc[_v06|_v01]/<set>/sheet_XX.jpg and reports/crop_qc[_v06|_v01]/<set>/review.csv (fill 'crop_ok' with
1 = joint centred, 0 = wrong region). Existing review.csv files are never overwritten.
"""
import argparse
import os
import sys

import cv2
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.visits import visit_paths  # noqa: E402

TILE, COLS, ROWS = 200, 8, 8
PER_MANUFACTURER = 32


def sheets(df, name, qc):
    out = os.path.join(qc, name)
    if os.path.exists(os.path.join(out, "review.csv")):
        print(f"{name}: review.csv exists, skipping")
        return
    os.makedirs(out, exist_ok=True)
    df = df.reset_index(drop=True)
    per = COLS * ROWS
    df["sheet"] = df.index // per + 1
    df["tile"] = df.index % per
    for s, g in df.groupby("sheet"):
        tiles = []
        for r in g.itertuples():
            im = cv2.resize(cv2.imread(os.path.join(ROOT, r.thumb_file)), (TILE, TILE))
            m = TILE // 2
            cv2.line(im, (0, m), (14, m), (0, 255, 255), 2)
            cv2.line(im, (TILE - 15, m), (TILE - 1, m), (0, 255, 255), 2)
            cv2.putText(im, str(r.tile), (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            tiles.append(im)
        while len(tiles) % COLS:
            tiles.append(np.full((TILE, TILE, 3), 255, np.uint8))
        sheet = np.vstack([np.hstack(tiles[i:i + COLS]) for i in range(0, len(tiles), COLS)])
        cv2.imwrite(os.path.join(out, f"sheet_{s:02d}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 80])
    df["crop_ok"] = ""
    df[["sheet", "tile", "knee_id", "auto_flags", "crop_ok"]].to_csv(os.path.join(out, "review.csv"), index=False)
    print(f"{name}: {len(df)} crops on {df.sheet.max()} sheets")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("n", nargs="?", type=int, default=192)
    ap.add_argument("seed", nargs="?", type=int, default=2026)
    ap.add_argument("extra", nargs="?")
    ap.add_argument("--visit", choices=["V00", "V01", "V06"], default="V00")
    a = ap.parse_args()
    p = visit_paths(a.visit)
    t = pd.read_csv(p["crop_table"], dtype={"accession_number": str})
    t["auto_flags"] = t.auto_flags.fillna("")
    clean = t[t.auto_flags == ""]
    if a.visit == "V00":
        rnd = clean.sample(a.n, random_state=a.seed)
    else:
        man = pd.read_csv(p["images"], dtype={"accession_number": str}).set_index("accession_number").manufacturer
        clean = clean.assign(manufacturer=clean.accession_number.map(man).fillna("unknown"))  # RG film scans carry no tag
        rnd = clean.groupby("manufacturer", group_keys=False).apply(
            lambda g: g.sample(min(PER_MANUFACTURER, len(g)), random_state=a.seed)).sort_values(["manufacturer", "knee_id"])
    sheets(rnd, "random", p["crop_qc"])
    sheets(t[t.auto_flags != ""].sort_values(["auto_flags", "knee_id"]), "flagged", p["crop_qc"])
    if a.extra:
        ids = set(pd.read_csv(a.extra).iloc[:, 0])
        sheets(t[t.knee_id.isin(ids)].sort_values("knee_id"), "extra", p["crop_qc"])


if __name__ == "__main__":
    main()
