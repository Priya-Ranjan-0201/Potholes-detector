"""Sliced Inference (SAHI) Helper for High-Resolution Road Imagery (Stage E).

Generates overlapping slices for large images (e.g. > 960 px) to improve recall
on small, distant potholes and fine cracks, mapping detected boxes back to global
image coordinates.

For standard resolution images (<= 960 px), passes through directly without overhead.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Tuple
import numpy as np


def generate_slices(
    img_h: int, img_w: int, slice_size: int = 640, overlap_ratio: float = 0.20
) -> List[Tuple[int, int, int, int]]:
    """Generate (x1, y1, x2, y2) crop coordinates covering the image with overlap."""
    if img_h <= slice_size and img_w <= slice_size:
        return [(0, 0, img_w, img_h)]

    step = int(slice_size * (1.0 - overlap_ratio))
    slices = []

    y_starts = list(range(0, max(1, img_h - slice_size + 1), step))
    if y_starts[-1] + slice_size < img_h:
        y_starts.append(img_h - slice_size)

    x_starts = list(range(0, max(1, img_w - slice_size + 1), step))
    if x_starts[-1] + slice_size < img_w:
        x_starts.append(img_w - slice_size)

    for ys in y_starts:
        ye = min(img_h, ys + slice_size)
        ys_adj = max(0, ye - slice_size)
        for xs in x_starts:
            xe = min(img_w, xs + slice_size)
            xs_adj = max(0, xe - slice_size)
            slices.append((xs_adj, ys_adj, xe, ye))

    return slices


def run_sliced_inference(
    img_bgr: np.ndarray,
    detect_fn: Callable[[np.ndarray], List[Dict[str, Any]]],
    min_dim_for_slicing: int = 1000,
    slice_size: int = 640,
    overlap_ratio: float = 0.20,
) -> List[Dict[str, Any]]:
    """Runs sliced inference if image exceeds min_dim_for_slicing, mapping boxes back to global space."""
    h, w = img_bgr.shape[:2]

    # If small enough, run standard single-frame inference
    if max(h, w) <= min_dim_for_slicing:
        return detect_fn(img_bgr)

    all_detections: List[Dict[str, Any]] = []

    # 1. Full-image global view (catches large defects)
    global_dets = detect_fn(img_bgr)
    all_detections.extend(global_dets)

    # 2. Local slices for fine/distant defects
    slices = generate_slices(h, w, slice_size=slice_size, overlap_ratio=overlap_ratio)
    for x1_s, y1_s, x2_s, y2_s in slices:
        crop = img_bgr[y1_s:y2_s, x1_s:x2_s]
        slice_dets = detect_fn(crop)
        for d in slice_dets:
            bx = d["box"]  # [x1, y1, x2, y2] in crop coordinates
            global_box = [
                float(bx[0] + x1_s),
                float(bx[1] + y1_s),
                float(bx[2] + x1_s),
                float(bx[3] + y1_s),
            ]
            d_copy = dict(d)
            d_copy["box"] = global_box
            all_detections.append(d_copy)

    return all_detections
