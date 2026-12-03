"""The reference paper's JSW pipeline on one knee crop:
CLAHE (clip 2.0, 8x8) -> DexiNed (zero-shot) -> threshold 100 -> template-matched intercondylar ROI
-> 8 regions -> femur/tibia edge tracing -> JSW per column -> medial/lateral minimum (mm).
"""
import os

import cv2
import numpy as np

from kneeoa.crops import oriented_crop
from kneeoa.traditional.dexined import dexined_edges
from kneeoa.traditional.edges import binarize, compartment_minima, region_bounds, trace_femur_tibia

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CROP_MM = 140.0
CROP_PX = 1000


def clahe(img_u8: np.ndarray, clip: float = 2.0, tiles: int = 8) -> np.ndarray:
    return cv2.createCLAHE(clipLimit=clip, tileGridSize=(tiles, tiles)).apply(img_u8)


def to_u8(a: np.ndarray) -> np.ndarray:
    lo, hi = np.percentile(a, [1, 99])
    return (np.clip((a - lo) / max(hi - lo, 1e-6), 0, 1) * 255).astype(np.uint8)


def fov_window(crop_px: int = CROP_PX, fov_mm: float = CROP_MM) -> tuple:
    """Start/end pixel of the centred field of view inside a full crop."""
    half = int(round(fov_mm / CROP_MM * crop_px / 2))
    return crop_px // 2 - half, crop_px // 2 + half


def prepared(crop_file: str, knee: str, out_px: int, fov_mm: float = CROP_MM) -> np.ndarray:
    """Centred fov_mm field of view of the oriented crop, resized to out_px, 8 bit, CLAHE-enhanced."""
    a = oriented_crop(crop_file, knee)
    s, e = fov_window(a.shape[0], fov_mm)
    a = cv2.resize(a[s:e, s:e], (out_px, out_px), interpolation=cv2.INTER_AREA)
    return clahe(to_u8(a))


def template_box(out_px: int, w_mm: float = 24, h_mm: float = 30, fov_mm: float = CROP_MM) -> tuple:
    """Centred box of the intercondylar template (the crop centre is the joint centre)."""
    mm = fov_mm / out_px
    w, h = int(round(w_mm / mm)), int(round(h_mm / mm))
    x0, y0 = (out_px - w) // 2, (out_px - h) // 2
    return x0, y0, x0 + w, y0 + h


def make_template(rows, out_px: int = 1000) -> np.ndarray:
    """Mean of the centred intercondylar boxes of the given knees (crop_file, knee pairs)."""
    x0, y0, x1, y1 = template_box(out_px)
    acc = [prepared(f, k, out_px)[y0:y1, x0:x1].astype(np.float32) for f, k in rows]
    return np.mean(acc, axis=0).astype(np.uint8)


def locate_roi(img_u8: np.ndarray, template_u8: np.ndarray) -> tuple:
    res = cv2.matchTemplate(img_u8, template_u8, cv2.TM_CCOEFF_NORMED)
    _, _, _, (x, y) = cv2.minMaxLoc(res)
    h, w = template_u8.shape
    return int(x), int(y), int(x + w), int(y + h)


def trace_traditional(crop_file, knee, out_px, model, template, gap_benchmark_mm, fov_mm=CROP_MM,
                      farther_tibia=False) -> tuple:
    """The paper's edge trace of one crop: (trace, regions, roi, mm_per_px).

    template is built by make_template at 1000 px over the full 140 mm crop (0.14 mm/px) and rescaled.
    """
    mm_per_px = fov_mm / out_px
    img = prepared(crop_file, knee, out_px, fov_mm)
    edges = binarize(dexined_edges(model, img))
    s = (CROP_MM / CROP_PX) / mm_per_px
    tmpl = cv2.resize(template, (max(1, int(round(template.shape[1] * s))), max(1, int(round(template.shape[0] * s)))),
                      interpolation=cv2.INTER_AREA)
    roi = locate_roi(img, tmpl)
    trace = trace_femur_tibia(edges, roi, gap_benchmark_mm / mm_per_px, farther_tibia)
    return trace, region_bounds(out_px, roi), roi, mm_per_px


def measure_jsw_traditional(crop_file, knee, out_px, model, template, gap_benchmark_mm, fov_mm=CROP_MM,
                            farther_tibia=False) -> dict:
    """Medial/lateral minimum JSW (crop-scale mm) by the paper's pipeline."""
    trace, regions, roi, mm_per_px = trace_traditional(crop_file, knee, out_px, model, template, gap_benchmark_mm,
                                                       fov_mm, farther_tibia)
    out = compartment_minima(trace, regions, mm_per_px)
    out.update({"roi_x0": roi[0], "roi_y0": roi[1], "roi_x1": roi[2], "roi_y1": roi[3],
                "n_interpolated": int(trace.interpolated.sum()) if len(trace) else 0})
    return out


def reference_from_train(labels, n_template: int = 50) -> tuple:
    """Part 1 references of the paper's pipeline (scripts/13): gap_benchmark = median OAI mcmjsw (crop scale) of
    train KL 0 knees; template from the first n_template of them by knee_id. labels: jsw_labels_v00 rows with
    mask_mcmjsw == 1 and an xrkl column."""
    k0 = labels[(labels.split == "train") & (labels.xrkl == 0)].sort_values("knee_id")
    t = k0.head(n_template)
    rows = [(f if os.path.isabs(f) else os.path.join(ROOT, f), k) for f, k in zip(t.crop_file, t.knee)]
    return float(k0.mcmjsw.median()), make_template(rows)
