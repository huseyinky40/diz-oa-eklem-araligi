"""Crop each knee from the verified bilateral PA X-rays at a fixed physical scale.

Localisation (no training, no labels used):
  1. Work at 1 mm/pixel (using the DICOM pixel spacing), intensities scaled by the 1st/99th percentile;
     MONOCHROME1 images are inverted so bone is bright.
  2. Split the image at the vertical midline: left half = patient's right knee, right half = left knee
     (layout verified on R/L lead markers, see reports/side_qc).
  3. Leg columns = largest run of columns brighter than half-way between the darkest and brightest column.
  4. Joint line = row y maximising N(y-d) + P(y+d), d in 2..6 mm, where N/P are the summed negative/positive
     vertical gradients across the leg columns: the femoral condyles' lower edge (bright -> dark) directly
     followed by the tibial plateau's upper edge (dark -> bright). Edges of black de-identification boxes
     are ignored; the top 15% and bottom 10% of rows are not searched. If the best row lies near the top or
     bottom of the image and the tissue above or below it is flat (texture < 0.3 x the leg's median row
     texture), it is treated as an exposure-border artefact: that region is excluded and the search repeated.
  5. Joint centre x = median column of horizontal-edge energy within +-6 mm of the joint line.

Crop: a CROP_MM x CROP_MM square centred on the joint centre, resampled to OUT_PX x OUT_PX (0.14 mm/pixel),
16-bit PNG with the original intensity values (after MONOCHROME1 inversion). Regions outside the image are 0.

Outputs (--visit V00, the default; --visit V06 / V01 write the same files with _v06 / _v01):
  data/processed/knee_crops_v00/<knee_id>.png           16-bit crops
  data/processed/knee_crops_v00_thumbs/<knee_id>.jpg    8-bit 320 px previews (display only)
  data/processed/knee_crops_v00.csv                     one row per knee: centre, box, scale, QC fields
Re-running skips knees whose crop already exists (use --force to redo).
"""
import argparse
import os
import sys
from multiprocessing import Pool

import cv2
import numpy as np
import pandas as pd
import pydicom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kneeoa.visits import visit_paths  # noqa: E402

WORK_MM = 1.0
CROP_MM = 140.0
OUT_PX = 1000
THUMB_PX = 320


def read_dicom(path):
    ds = pydicom.dcmread(path)
    a = ds.pixel_array.astype(np.float32)
    if ds.PhotometricInterpretation == "MONOCHROME1":
        a = float(2 ** int(ds.BitsStored) - 1) - a
    spacing = getattr(ds, "PixelSpacing", None) or getattr(ds, "ImagerPixelSpacing")
    return a, float(spacing[0])


def scale01(a):
    lo, hi = np.percentile(a, [1, 99])
    return np.clip((a - lo) / max(hi - lo, 1e-6), 0, 1).astype(np.float32)


def leg_columns(h):
    H = h.shape[0]
    col = cv2.GaussianBlur(h, (0, 0), 3)[int(H * .1):int(H * .9)].mean(0)
    on = np.append(col > col.min() + 0.5 * (col.max() - col.min()), False)
    runs, start = [], None
    for i, v in enumerate(on):
        if v and start is None:
            start = i
        if not v and start is not None:
            runs.append((i - start, start, i))
            start = None
    _, c0, c1 = max(runs)
    return c0, c1


def locate_joint(h):
    """Joint centre (x, y) in 1 mm/pixel coordinates of one image half, plus an edge-pair score."""
    H, W = h.shape
    c0, c1 = leg_columns(h)
    gy_full = cv2.Sobel(cv2.GaussianBlur(h, (0, 0), 1.0), cv2.CV_32F, 0, 1, ksize=3)
    gy_full[cv2.dilate((h < 0.02).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0] = 0
    gy = gy_full[:, c0:c1]
    smooth = lambda v, s=1.5: cv2.GaussianBlur(v.reshape(-1, 1).astype(np.float32), (0, 0), s).ravel()  # noqa: E731
    neg = smooth(np.maximum(-gy, 0).sum(1))
    pos = smooth(np.maximum(gy, 0).sum(1))
    ys = np.arange(int(H * .15), int(H * .90))
    pair = np.full(H, -1.0, np.float32)
    for d in range(2, 7):
        ok = ys[(ys - d >= 0) & (ys + d < H)]
        pair[ok] = np.maximum(pair[ok], neg[ok - d] + pos[ok + d])
    # texture (high-pass std) 8-30 mm above/below a row, relative to the leg's median row texture: bone
    # above and below a true joint is textured; an exposure/collimation border has a flat side
    rowtex = (h - cv2.GaussianBlur(h, (0, 0), 3))[:, c0:c1].std(1)
    med_tex = max(float(np.median(rowtex[ys])), 1e-6)

    def tex_ratio(y):
        a, b = rowtex[max(0, y - 30):max(1, y - 8)], rowtex[y + 8:y + 30]
        return min(a.mean() if a.size else 0.0, b.mean() if b.size else 0.0) / med_tex

    def suspicious(y):
        return (y < H * .22 or y > H * .86) and tex_ratio(y) < 0.3

    allowed = np.zeros(H, bool)
    allowed[ys] = True
    yj = int(np.argmax(np.where(allowed, pair, -1)))
    retried = False
    if suspicious(yj):
        # border artefact: exclude it and everything between it and the image edge, then search again
        if yj < H / 2:
            allowed[:yj + 25] = False
        else:
            allowed[yj - 25:] = False
        if allowed.any():
            y2 = int(np.argmax(np.where(allowed, pair, -1)))
            if not suspicious(y2):
                yj, retried = y2, True
    score = float(pair[yj])
    band = np.abs(gy[max(0, yj - 6):yj + 7]).sum(0)
    band = cv2.GaussianBlur(band.reshape(1, -1), (0, 0), 3).ravel()
    cs = np.cumsum(band) / max(band.sum(), 1e-6)
    xj = c0 + int(np.searchsorted(cs, 0.5))
    # normalise the score by leg width so it is comparable across images
    return xj, yj, score / max(c1 - c0, 1), c0, c1, round(tex_ratio(yj), 3), retried


def crop(a, spacing, cx, cy):
    """Square CROP_MM crop centred on native pixel (cx, cy), resampled to OUT_PX."""
    half = CROP_MM / 2 / spacing
    x0, y0 = int(round(cx - half)), int(round(cy - half))
    size = int(round(2 * half))
    H, W = a.shape
    out = np.zeros((size, size), np.float32)
    sx0, sy0, sx1, sy1 = max(x0, 0), max(y0, 0), min(x0 + size, W), min(y0 + size, H)
    out[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = a[sy0:sy1, sx0:sx1]
    pad = 1 - (max(sx1 - sx0, 0) * max(sy1 - sy0, 0)) / (size * size)
    interp = cv2.INTER_AREA if size > OUT_PX else cv2.INTER_LINEAR
    return cv2.resize(out, (OUT_PX, OUT_PX), interpolation=interp), (x0, y0, x0 + size, y0 + size), pad


def thumbnail(c):
    # display window from the central 60% of the crop (the joint), so soft tissue/background do not dominate
    m = int(OUT_PX * 0.2)
    body = c[m:-m, m:-m]
    body = body[body > 0]
    lo, hi = np.percentile(body, [2, 98]) if body.size else (0, 1)
    t = np.clip((c - lo) / max(hi - lo, 1e-6), 0, 1)
    return cv2.resize((t * 255).astype(np.uint8), (THUMB_PX, THUMB_PX), interpolation=cv2.INTER_AREA)


def process(job):
    r, force, crops, thumbs = job
    out = []
    ids = {1: f"{r['src_subject_id']}_R", 2: f"{r['src_subject_id']}_L"}
    if not force and all(os.path.exists(os.path.join(crops, f"{k}.png")) for k in ids.values()):
        return None
    a, spacing = read_dicom(os.path.join(ROOT, r["dicom_file"]))
    f = spacing / WORK_MM
    small = scale01(cv2.resize(a, (int(a.shape[1] * f), int(a.shape[0] * f)), interpolation=cv2.INTER_AREA))
    W = small.shape[1]
    # image left half = patient's right knee (side 1); right half = left knee (side 2)
    for side, off, h in ((1, 0, small[:, :W // 2]), (2, W // 2, small[:, W // 2:])):
        xj, yj, score, c0, c1, tex, retried = locate_joint(h)
        cx, cy = (off + xj + 0.5) / f, (yj + 0.5) / f
        c, box, pad = crop(a, spacing, cx, cy)
        kid = ids[side]
        cv2.imwrite(os.path.join(crops, f"{kid}.png"), np.clip(c, 0, 65535).astype(np.uint16))
        cv2.imwrite(os.path.join(thumbs, f"{kid}.jpg"), thumbnail(c), [cv2.IMWRITE_JPEG_QUALITY, 85])
        out.append({
            "knee_id": kid, "src_subject_id": r["src_subject_id"], "accession_number": r["accession_number"],
            "side": side, "knee": "R" if side == 1 else "L",
            "center_x_px": round(cx, 1), "center_y_px": round(cy, 1),
            "center_y_rel": round(cy / a.shape[0], 3), "box_x0": box[0], "box_y0": box[1],
            "box_x1": box[2], "box_y1": box[3], "native_spacing_mm": spacing,
            "out_spacing_mm": CROP_MM / OUT_PX, "crop_mm": CROP_MM, "pad_fraction": round(pad, 4),
            "joint_score": round(score, 4), "leg_width_mm": c1 - c0, "joint_texture_ratio": tex,
            "border_retry": retried,
            # medial side faces the other knee: right of the crop for a right knee, left for a left knee
            "medial_side_in_crop": "right" if side == 1 else "left",
            "crop_file": f"{os.path.relpath(crops, ROOT)}/{kid}.png",
            "thumb_file": f"{os.path.relpath(thumbs, ROOT)}/{kid}.jpg",
        })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int, default=max(os.cpu_count() - 3, 1))
    ap.add_argument("--limit", type=int, default=0, help="process only the first N images (testing)")
    ap.add_argument("--visit", choices=["V00", "V01", "V06"], default="V00")
    a = ap.parse_args()

    p = visit_paths(a.visit)
    TABLE = p["crop_table"]
    os.makedirs(p["crops"], exist_ok=True)
    os.makedirs(p["thumbs"], exist_ok=True)
    img = pd.read_csv(p["images"], dtype={"accession_number": str})
    if a.limit:
        img = img.head(a.limit)
    jobs = [(r, a.force, p["crops"], p["thumbs"])
            for r in img[["src_subject_id", "accession_number", "dicom_file"]].to_dict("records")]
    rows = []
    with Pool(a.workers) as pool:
        for i, res in enumerate(pool.imap_unordered(process, jobs, chunksize=4), 1):
            if res:
                rows += res
            if i % 500 == 0:
                print(f"  {i}/{len(jobs)} images", flush=True)
    new = pd.DataFrame(rows)
    if os.path.exists(TABLE) and not a.force:
        old = pd.read_csv(TABLE, dtype={"accession_number": str})
        new = pd.concat([old[~old.knee_id.isin(new.knee_id)] if len(new) else old, new])
    new = new.sort_values("knee_id")

    # automatic QC flags (thresholds documented in reports/crop_qc)
    lo = new.joint_score.quantile(0.01)
    dy = new.pivot_table(index="src_subject_id", columns="knee", values="center_y_px").pipe(
        lambda p: (p["R"] - p["L"]).abs())
    sp = new.groupby("src_subject_id").native_spacing_mm.first()
    new["lr_height_diff_mm"] = new.src_subject_id.map((dy * sp).round(1))
    flags = []
    for r in new.itertuples():
        f = []
        if r.pad_fraction > 0.05:
            f.append("crop_outside_image")
        if r.joint_score < lo:
            f.append("low_joint_score")
        if r.lr_height_diff_mm > 30:
            f.append("knees_at_different_heights")
        if (r.center_y_rel < 0.22 or r.center_y_rel > 0.86) and r.joint_texture_ratio < 0.3:
            f.append("possible_border_artefact")
        flags.append(";".join(f))
    new["auto_flags"] = flags
    new.to_csv(TABLE, index=False)
    print(f"knees in table: {len(new)}; flagged: {(new.auto_flags != '').sum()}")
    print(new.auto_flags.str.split(";").explode().value_counts().to_string())


if __name__ == "__main__":
    main()
