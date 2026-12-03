"""Make contact sheets for checking which image half shows the patient's right knee.

OAI bilateral PA images carry lead R/L markers; DICOM PatientOrientation is empty, so the
right/left layout has to be confirmed visually. This samples verified images across scanner
manufacturers and writes 3x3 contact sheets (whole image, downsampled, display-normalised).

Usage: .venv/bin/python scripts/05_side_marker_qc.py [n_per_manufacturer] [seed] [round_name] [visit]
  visit V00 (default), V06 or V01; round_name may be "" for none.
Output: reports/side_qc[_v06|_v01]/[round_name/]sheet_XX.png and sample.csv; an existing sample.csv is never overwritten (fill in the 'r_marker_half'
column after looking at the sheets).
"""
import os
import sys

import numpy as np
import pandas as pd
import pydicom
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.visits import visit_paths  # noqa: E402

TILE = 620


def display(ds):
    a = ds.pixel_array.astype(np.float32)
    lo, hi = np.percentile(a, [1, 99.5])
    a = np.clip((a - lo) / max(hi - lo, 1), 0, 1)
    if ds.PhotometricInterpretation == "MONOCHROME1":
        a = 1 - a
    im = Image.fromarray((a * 255).astype(np.uint8))
    im.thumbnail((TILE, TILE))
    return im


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    paths = visit_paths(sys.argv[4] if len(sys.argv) > 4 else "V00")
    out = os.path.join(paths["side_qc"], sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else paths["side_qc"]
    if os.path.exists(os.path.join(out, "sample.csv")):
        raise SystemExit(f"{out}/sample.csv exists (reviewed results); choose another round name")
    ver = pd.read_csv(paths["verification"])
    ok = ver[ver.status == "ok"].copy()
    ok["manufacturer"] = ok.manufacturer.fillna("unknown") + "|" + ok.modality
    sample = ok.groupby("manufacturer", group_keys=False).apply(lambda g: g.sample(min(n, len(g)), random_state=seed))
    os.makedirs(out, exist_ok=True)
    sample = sample.reset_index(drop=True)
    sample["sheet"] = sample.index // 9 + 1
    for sheet, g in sample.groupby("sheet"):
        canvas = Image.new("L", (3 * TILE, 3 * (TILE + 24)), 255)
        draw = ImageDraw.Draw(canvas)
        for i, r in enumerate(g.itertuples()):
            im = display(pydicom.dcmread(os.path.join(ROOT, r.dicom_file)))
            x, y = (i % 3) * TILE, (i // 3) * (TILE + 24)
            canvas.paste(im, (x, y + 24))
            draw.text((x + 4, y + 4), f"#{r.Index} {r.src_subject_id} {r.manufacturer}", fill=0)
        canvas.save(os.path.join(out, f"sheet_{sheet:02d}.png"))
    sample["r_marker_half"] = ""
    sample[["sheet", "src_subject_id", "accession_number", "manufacturer", "dicom_file", "r_marker_half"]].to_csv(
        os.path.join(out, "sample.csv"), index_label="tile")
    print(sample.groupby("manufacturer").size().to_string())
    print("sheets:", sample.sheet.max())


if __name__ == "__main__":
    main()
