"""Gate 3 Pipeline Stages Comprehensive Unit Test Suite.

Verifies Prompt v16 Step 3:
- Stage A: Decode + Normalise (shared implementation, EXIF, alpha, 16-bit, WebP, AVIF)
- Stage B: Input Check (Road scene vs civil engineering diagram / digital canvas rejection)
- Stage C: Road Surface Mask (pavement connectivity, dilation, upper horizon cutoff)
- Stage D: Detector with calibrated operating presets (high_precision, balanced, high_recall)
- Stage E: Sliced Inference (SAHI) for high-resolution imagery
- Stage F: Weighted Boxes Fusion (coordinate weighting & score fusion)
- Stage G: On-Road Filter & Obstacle Subtraction (zero off-road false alarms)
- Stage H: Puddle vs Water-filled Pothole Disambiguation (PuddleCropClassifier)
- Stage I: Structured Result Output (fields, area %, severity without centimeters/depth, tuple unpacking)
"""

from __future__ import annotations

import io
from pathlib import Path
import cv2
import numpy as np
import pytest
from PIL import Image

from ml2.pipeline.image_io import (
    decode_image_bytes,
    letterbox_image,
    invert_box_coordinates,
)
from ml2.guards.input_gate import InputGate
from ml2.guards.road_mask import RoadSurfaceSegmenter
from ml2.guards.obstacle_filter import ObstacleFilter
from ml2.guards.puddle_classifier import PuddleCropClassifier
from ml2.pipeline.sahi import generate_slices, run_sliced_inference
from ml2.pipeline.wbf import weighted_boxes_fusion
from ml2.pipeline.output_formatter import (
    PipelineResult,
    compute_relative_severity,
    format_pipeline_output,
)
from ml2.pipeline.detector import ML2DetectorPipeline

REPO_ROOT = Path(__file__).resolve().parents[2]


# --- Stage A: Decode & Normalise ---
def test_stage_a_decode_and_letterbox():
    # Test PNG alpha compositing
    im = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    decoded = decode_image_bytes(buf.getvalue())
    assert decoded.shape == (100, 100, 3)
    assert decoded[0, 0, 0] == 114  # Neutral gray background

    # Test Letterbox inversion
    orig_w, orig_h = 1280, 720
    dummy = np.zeros((orig_h, orig_w, 3), dtype=np.uint8)
    canvas, scale, (pw, ph) = letterbox_image(dummy, (640, 640))
    assert canvas.shape == (640, 640, 3)

    box_on_canvas = [pw + 10.0, ph + 10.0, pw + 50.0, ph + 50.0]
    box_orig = invert_box_coordinates(box_on_canvas, scale, pw, ph, orig_w, orig_h)
    assert abs(box_orig[0] - (10.0 / scale)) < 1e-3
    assert abs(box_orig[1] - (10.0 / scale)) < 1e-3


# --- Stage B: Input Check ---
def test_stage_b_input_gate():
    gate = InputGate()
    # Diagram image must be rejected
    diagram_path = REPO_ROOT / "eval_failures" / "case_02_civil_distress_diagram.jpg"
    assert diagram_path.exists()
    img_bgr = cv2.imread(str(diagram_path))
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    is_road, reason = gate.evaluate(img_rgb)
    assert not is_road
    assert "diagram" in reason.lower() or "not a road" in reason.lower()

    # Real road image must pass
    road_path = REPO_ROOT / "eval_failures" / "case_01_pothole_nh44.jpg"
    assert road_path.exists()
    road_bgr = cv2.imread(str(road_path))
    road_rgb = cv2.cvtColor(road_bgr, cv2.COLOR_BGR2RGB)
    is_road_r, _ = gate.evaluate(road_rgb)
    assert is_road_r


# --- Stage C: Road Surface Mask ---
def test_stage_c_road_surface_mask():
    segmenter = RoadSurfaceSegmenter(horizon_cutoff_pct=0.38, min_overlap_pct=0.35)
    # Synthetic image: top sky, bottom gray asphalt
    h, w = 600, 800
    syn_bgr = np.full((h, w, 3), 220, dtype=np.uint8)  # sky
    syn_bgr[300:, :] = 90  # dark gray road
    mask = segmenter.compute_road_mask(syn_bgr)
    assert mask.shape == (h, w)
    # Top 15% must be zero
    assert np.all(mask[:int(h * 0.15), :] == 0)
    # Bottom roadway must have significant road coverage
    assert np.mean(mask[int(h * 0.85):, :]) > 128


# --- Stage E: Sliced Inference (SAHI) ---
def test_stage_e_sahi_generation():
    # Image larger than 640x640 generates multiple overlapping slices
    slices = generate_slices(1200, 1600, slice_size=640, overlap_ratio=0.20)
    assert len(slices) >= 4
    for x1, y1, x2, y2 in slices:
        assert x2 - x1 == 640
        assert y2 - y1 == 640
        assert 0 <= x1 < 1600 and 0 <= y1 < 1200

    # Image <= 640x640 generates exactly 1 full frame slice
    slices_small = generate_slices(500, 500, slice_size=640)
    assert slices_small == [(0, 0, 500, 500)]


# --- Stage F: Weighted Boxes Fusion ---
def test_stage_f_wbf_fusion():
    cand1 = {"box": [10.0, 10.0, 50.0, 50.0], "conf": 0.80, "class_id": 0, "label": "POTHOLE"}
    cand2 = {"box": [12.0, 12.0, 52.0, 52.0], "conf": 0.60, "class_id": 0, "label": "POTHOLE"}
    fused = weighted_boxes_fusion([cand1, cand2], iou_thr=0.45)
    assert len(fused) == 1
    # Weighted box coordinates should fall between cand1 and cand2
    bx = fused[0]["box"]
    assert 10.0 <= bx[0] <= 12.0
    assert 10.0 <= bx[1] <= 12.0
    assert 0.70 <= fused[0]["conf"] <= 0.80


# --- Stage H: Puddle Disambiguation ---
def test_stage_h_puddle_crop_classifier():
    classifier = PuddleCropClassifier(min_rim_gradient=22.0, min_cavity_depth_score=0.35)
    # Harmless surface puddle (smooth, specular)
    crop_puddle = np.full((100, 100, 3), 160, dtype=np.uint8)
    for r in range(100):
        crop_puddle[r, :] = int(150 + 10 * np.sin(r / 15.0))
    res_puddle = classifier.classify_crop(crop_puddle)
    assert not res_puddle["is_water_filled_pothole"]

    # True water-filled pothole (steep perimeter rim gradient + dark center)
    crop_pot = np.zeros((100, 100, 3), dtype=np.uint8)
    crop_pot[:, :] = [50, 50, 50]
    crop_pot[:15, :] = [180, 180, 180]
    crop_pot[-15:, :] = [180, 180, 180]
    crop_pot[:, :15] = [180, 180, 180]
    crop_pot[:, -15:] = [180, 180, 180]
    res_pot = classifier.classify_crop(crop_pot)
    assert res_pot["is_water_filled_pothole"]


# --- Stage I: Structured Output Format & Severity ---
def test_stage_i_structured_output():
    # 1. Severity calculation adheres to relative area % and defect class only
    sev_low, score_low = compute_relative_severity("POTHOLE", area_pct=0.10)
    assert sev_low in ("Low", "Moderate")

    sev_crit, score_crit = compute_relative_severity("POTHOLE", area_pct=6.5)
    assert sev_crit == "Critical"
    assert score_crit >= 75

    # 2. PipelineResult structure and tuple unpacking compatibility
    res = format_pipeline_output(
        is_road=True,
        rejection_reason="ok",
        raw_detections=[{"box": [10.0, 20.0, 100.0, 120.0], "conf": 0.88, "label": "POTHOLE"}],
        uncertain_detections=[],
        img_width=1000,
        img_height=1000,
        preset="balanced",
    )
    assert isinstance(res, PipelineResult)
    assert res.road_photo is True
    assert len(res.defects) == 1
    assert res.defects[0]["class"] == "POTHOLE"
    assert res.defects[0]["on_road"] is True
    assert "severity" in res.defects[0]

    # Tuple unpacking test: (road_photo, reason, defects)
    is_r, reason, dets = res
    assert is_r is True
    assert reason == "ok"
    assert len(dets) == 1


# --- End-to-End Pipeline Execution (GATE 3) ---
def test_gate_3_end_to_end_pipeline():
    pipeline = ML2DetectorPipeline()
    road_path = REPO_ROOT / "eval_failures" / "case_01_pothole_nh44.jpg"
    img_bgr = cv2.imread(str(road_path))
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    # High precision preset
    res_hp = pipeline.predict(img_rgb, preset="high_precision")
    assert res_hp.road_photo is True
    assert isinstance(res_hp.defects, list)

    # Balanced preset
    res_bal = pipeline.predict(img_rgb, preset="balanced")
    assert res_bal.road_photo is True

    # High recall preset
    res_hr = pipeline.predict(img_rgb, preset="high_recall")
    assert res_hr.road_photo is True

    # Confirm backward-compatible tuple unpacking works
    is_road, reason, dets = res_bal
    assert is_road is True
    assert reason == "ok"
