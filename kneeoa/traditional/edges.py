"""Edge tracing of the reference paper (Helaly et al., MBEC 2025), Algorithms 1-4, and JSW minima.

Crops are oriented so the medial side is on the right (kneeoa.crops.oriented_crop):
lateral compartment = regions r1-r3 (left), medial = r6-r8 (right), r4-r5 = intercondylar ROI.
Notes where the paper leaves details open (also listed in reports/part1_traditional_selection.md):
  - an edge point is the centre row of a vertical run of edge pixels inside the ROI rows;
  - "connected" to the previous point = within MAX_STEP rows in the next column (8-connectivity);
  - expected slope per region when scanning inward: r1/r8 downward (+1 row), r2/r7 flat, r3/r6 upward;
  - a missing segment is searched for only up to the end of the current region (Algorithm 4 precondition);
  - femur and tibia are distinct edges at least MIN_SEP rows apart, also for a predicted segment;
  - Algorithm 2's "span >= half of a region" = both start edges stay connected for half a region's width;
  - Algorithm 3's gap_allowed = gap_benchmark / 2 bounds how far a predicted segment (Algorithm 4) may
    lie from the edge's last row; column-to-column linking itself uses the tighter MAX_STEP;
  - when Algorithm 4 finds no continuation, the scan restarts with a new start pair further inward
    (columns where the two edges are fused are left out rather than given a guessed width);
  - Algorithm 3 lines 7-10 (optional, `farther_tibia`): an edge below the tibia edge, at most gap_benchmark
    from it and at most 2*gap_benchmark from the femur, that runs alongside it for half a region becomes
    the tibia edge; the farthest such edge wins. Off by default: the reported run (v2) was made without it.
"""
import numpy as np
import pandas as pd

MAX_STEP = 2
MIN_SEP = 2
SLOPE = {0: 1, 1: 0, 2: -1, 3: 0, 4: 0, 5: -1, 6: 0, 7: 1}  # region index -> expected dy moving inward
FLAT = {1, 6}                                               # r2, r7: fill missing parts with a constant row


def binarize(edge_u8: np.ndarray, thr: int = 100) -> np.ndarray:
    """Edge pixels are the dark ones (official DexiNed maps: dark edges on white)."""
    return edge_u8 < thr


def region_bounds(width: int, roi) -> list:
    """Eight (start, end) column ranges of Algorithm 1, steps 1-9."""
    x0, _, x1, _ = roi
    left = np.rint(np.linspace(width // 8, x0, 4)).astype(int)
    right = np.rint(np.linspace(x1, 7 * width // 8, 4)).astype(int)
    mid = (x0 + x1) // 2
    return ([(int(left[i]), int(left[i + 1])) for i in range(3)] + [(x0, mid), (mid, x1)]
            + [(int(right[i]), int(right[i + 1])) for i in range(3)])


def _runs(col: np.ndarray, y0: int) -> list:
    ys = np.where(col)[0]
    if ys.size == 0:
        return []
    groups = np.split(ys, np.where(np.diff(ys) > 1)[0] + 1)
    return [int(round(g.mean())) + y0 for g in groups]


def _pick(cands, prev, dy, max_step):
    near = [y for y in cands if abs(y - prev) <= max_step]
    return min(near, key=lambda y: abs(y - (prev + dy))) if near else None


def _persists(cand, cols, i, f, t, span) -> bool:
    nxt = cols[i + 1:i + span]
    for c in nxt:
        f, t = _pick(cand[c], f, 0, MAX_STEP), _pick(cand[c], t, 0, MAX_STEP)
        if f is None or t is None or t - f < MIN_SEP:
            return False
    return len(nxt) == span - 1


def _farther_tibia(cand, cols, i, f, t, gap, span):
    """Algorithm 3, lines 7-10: reassign the tibia edge to a valid edge farther from the previous one."""
    for y in sorted(cand[cols[i]], reverse=True):
        if t + MIN_SEP <= y <= t + gap and y - f <= 2 * gap and _persists(cand, cols, i, t, y, span):
            return y
    return t


def _start(cand, cols, i, y0, y1, gap, span, allowed=lambda c: True):
    """Algorithm 2: first column (index >= i) whose consecutive edge rows MIN_SEP..2*gap apart
    both stay connected for `span` columns."""
    while i < len(cols) and allowed(cols[i]):
        pts = [y for y in cand[cols[i]] if y0 + 2 <= y <= y1 - 3]
        for a, b in zip(pts, pts[1:]):
            if MIN_SEP <= b - a <= 2 * gap and _persists(cand, cols, i, a, b, span):
                return i, a, b
        i += 1
    return None


def _trace_half(e, roi, regions, cols, gap, farther_tibia=False):
    x0, y0, x1, y1 = roi
    region_of = {c: i for i, (a, b) in enumerate(regions) for c in range(a, b)}
    if not cols:                                        # ROI beyond the w/8..7w/8 band: nothing to scan
        return []
    cand = {c: _runs(e[y0:y1, c], y0) for c in cols}
    inward = cols[-1] > cols[0]
    a, b = regions[region_of[cols[0]]]
    span = max(1, (b - a) // 2)                         # span_allowed: half of a medial/lateral region
    rows = []
    s = _start(cand, cols, 0, y0, y1, gap, span, lambda c: region_of.get(c) in (0, 7))
    while s is not None:
        i, f, t = s
        if farther_tibia:
            t = _farther_tibia(cand, cols, i, f, t, gap, span)
        rows.append((cols[i], f, t, False))
        i += 1
        # Algorithms 1, 3, 4: column-wise scan toward the middle
        while i < len(cols):
            c = cols[i]
            r = region_of.get(c, 3)
            nf, nt = _pick(cand[c], f, SLOPE[r], MAX_STEP), _pick(cand[c], t, SLOPE[r], MAX_STEP)
            if nf is not None and nt is not None and not (MIN_SEP <= nt - nf <= 2 * gap):
                nf, nt = (None, nt) if abs(nf - f) > abs(nt - t) else (nf, None)
            if nf is not None and nt is not None:
                f, t = nf, (_farther_tibia(cand, cols, i, nf, nt, gap, span) if farther_tibia else nt)
                rows.append((c, f, t, False))
                i += 1
                continue
            # Algorithm 4: predict the missing segment from the next valid point in the same region,
            # following the other edge alongside so the prediction never lands on it
            missing_f = nf is None
            last, o = (f, t) if missing_f else (t, f)
            side = -1 if missing_f else 1                   # femur rows lie above (smaller than) tibia rows
            end = regions[r][1] if inward else regions[r][0] - 1
            found, track = None, []
            for k in range(i, len(cols)):
                if not (cols[k] < end if inward else cols[k] > end):
                    break
                p = _pick(cand[cols[k]], o, SLOPE[r], MAX_STEP)
                o = p if p is not None else o
                ok = [y for y in cand[cols[k]] if MIN_SEP <= side * (y - o) <= 2 * gap and abs(y - last) <= gap / 2
                      and (abs(y - last) <= MAX_STEP if r in FLAT else np.sign(y - last) in (0, SLOPE[r]))]
                if k > i and ok:
                    found = (k, min(ok, key=lambda y: abs(y - last)))
                    break
                track.append(o)
            if found is None:
                break
            k, yp = found
            for j in range(i, k):
                frac = (j - i + 1) / (k - i + 1)
                fill = yp if r in FLAT else int(round(last + frac * (yp - last)))
                rows.append((cols[j], *((fill, track[j - i]) if missing_f else (track[j - i], fill)), True))
            f, t = (yp, o) if missing_f else (o, yp)
            i = k
        s = _start(cand, cols, i + 1, y0, y1, gap, span) if i < len(cols) else None
    return rows


def trace_femur_tibia(edges_bool: np.ndarray, roi, gap_benchmark_px: float, farther_tibia: bool = False) -> pd.DataFrame:
    """Femur and tibia edge rows per column, scanning each half from outside toward the middle."""
    H, W = edges_bool.shape
    regions = region_bounds(W, roi)
    mid = (roi[0] + roi[2]) // 2
    left = list(range(regions[0][0], mid))
    right = list(range(regions[7][1] - 1, mid - 1, -1))
    rows = _trace_half(edges_bool, roi, regions, left, gap_benchmark_px, farther_tibia)
    rows += _trace_half(edges_bool, roi, regions, right, gap_benchmark_px, farther_tibia)
    return (pd.DataFrame(rows, columns=["col", "femur_y", "tibia_y", "interpolated"])
            .drop_duplicates("col").sort_values("col").reset_index(drop=True))


def compartment_minima(trace: pd.DataFrame, regions, mm_per_px: float) -> dict:
    gap = trace.tibia_y - trace.femur_y
    lat = trace.col.between(regions[0][0], regions[2][1] - 1)
    med = trace.col.between(regions[5][0], regions[7][1] - 1)
    return {"medial_min_mm": float(gap[med].min() * mm_per_px) if med.any() else np.nan,
            "lateral_min_mm": float(gap[lat].min() * mm_per_px) if lat.any() else np.nan,
            "n_medial_cols": int(med.sum()), "n_lateral_cols": int(lat.sum())}
