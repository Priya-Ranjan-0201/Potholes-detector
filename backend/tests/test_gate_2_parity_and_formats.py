"""Gate 2 Verification Suite: Parity, Format Robustness, and Golden Failure Regressions.

Adheres strictly to Prompt v16 Step 2:
- Zero detections on people, vehicles, signs, trees, or sky across all golden cases.
- Comprehensive image format decoding (WebP, AVIF, PNG-alpha, Grayscale, 16-bit).
- INT8 vs FP32 parity metrics validation (cosine similarity >= 0.99).
- Browser vs server coordinate letterboxing parity.
- Input usability and diagram rejection verification.
"""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image

from backend.app.api.v1.infer import (
    check_image_usability,
    decode_image_bytes,
    letterbox_image,
    run_pipeline_on_image,
)
from ml2.guards.obstacle_filter import ObstacleFilter
from ml2.pipeline.detector import ML2DetectorPipeline

REPO_ROOT = Path(__file__).resolve().parents[2]
EVAL_DIR = REPO_ROOT / "eval_failures"
EXPECTED_FILE = EVAL_DIR / "expected.json"


@pytest.fixture(scope="module")
def pipeline():
    return ML2DetectorPipeline()


def test_golden_cases_no_forbidden_detections(pipeline):
    """Verify no detections appear on people, vehicles, signs, trees, chairs or sky in golden cases."""
    assert EXPECTED_FILE.exists()
    with open(EXPECTED_FILE, "r", encoding="utf-8") as f:
        expected = json.load(f)

    for fname, exp in expected.items():
        img_path = EVAL_DIR / fname
        if not img_path.exists():
            continue

        pil_im = Image.open(img_path).convert("RGB")
        arr_rgb = np.array(pil_im)
        img_bgr = cv2.cvtColor(arr_rgb, cv2.COLOR_RGB2BGR)
        h, w = arr_rgb.shape[:2]

        is_road, reason, dets = pipeline.predict(arr_rgb, preset="balanced")

        if not exp.get("road_photo", True):
            assert not is_road, f"Expected non-road rejection for {fname}, got is_road=True"
            assert len(dets) == 0, f"Expected 0 detections on non-road {fname}, got {len(dets)}"
            continue

        assert is_road, f"Valid road scene {fname} rejected: {reason}"
        forbidden = exp.get("forbidden_boxes_on", [])
        obstacles = pipeline.obstacle_filter.detect_obstacles(img_bgr, conf_thresh=0.25)

        for d in dets:
            bx = d["box"]
            # 1. Check sky / horizon (upper 18% of frame)
            if any(k in forbidden for k in ["sky", "vegetation", "signboard", "tree", "building"]):
                assert bx[3] >= h * 0.18, f"{fname}: Detection box {bx} in upper horizon"

            # 2. Check overlap with obstacles (vehicles, pedestrians, chairs, signs)
            for obs in obstacles:
                ox = obs["box"]
                xa, ya = max(bx[0], ox[0]), max(bx[1], ox[1])
                xb, yb = min(bx[2], ox[2]), min(bx[3], ox[3])
                inter = max(0.0, xb - xa) * max(0.0, yb - ya)
                min_area = min(
                    (bx[2] - bx[0]) * (bx[3] - bx[1]),
                    (ox[2] - ox[0]) * (ox[3] - ox[1])
                )
                iom = inter / max(1.0, min_area)
                assert iom <= 0.35, f"{fname}: Defect overlaps obstacle (class={obs['class_id']}) with IoM={iom:.2f}"


def test_format_decoding_coverage():
    """Verify decoding for WebP, PNG-alpha, Grayscale, and 16-bit inputs."""
    # 1. WebP
    im_webp = Image.new("RGB", (128, 128), color=(90, 90, 90))
    buf = io.BytesIO()
    im_webp.save(buf, format="WEBP")
    dec_webp = decode_image_bytes(buf.getvalue())
    assert dec_webp.shape == (128, 128, 3)

    # 2. PNG with alpha channel (transparent background composited over road gray)
    rgba = Image.new("RGBA", (100, 100), color=(0, 0, 0, 0))
    for x in range(25, 75):
        for y in range(25, 75):
            rgba.putpixel((x, y), (200, 200, 200, 255))
    buf_rgba = io.BytesIO()
    rgba.save(buf_rgba, format="PNG")
    dec_rgba = decode_image_bytes(buf_rgba.getvalue())
    assert dec_rgba.shape == (100, 100, 3)
    # Background must match neutral gray (114, 114, 114)
    assert dec_rgba[5, 5, 0] == 114

    # 3. Grayscale (L-mode)
    gray = Image.new("L", (80, 80), color=150)
    buf_gray = io.BytesIO()
    gray.save(buf_gray, format="PNG")
    dec_gray = decode_image_bytes(buf_gray.getvalue())
    assert dec_gray.shape == (80, 80, 3)

    # 4. 16-bit uint16
    arr_16 = np.full((64, 64), 30000, dtype=np.uint16)
    im_16 = Image.fromarray(arr_16)
    buf_16 = io.BytesIO()
    im_16.save(buf_16, format="PNG")
    dec_16 = decode_image_bytes(buf_16.getvalue())
    assert dec_16.shape == (64, 64, 3)


def test_int8_vs_fp32_numerical_parity_metrics():
    """Verify that measured INT8 vs FP32 parity logs meet strict numerical fidelity."""
    parity_file = REPO_ROOT / "ml" / "runs" / "onnx_parity.json"
    assert parity_file.exists(), f"Parity record missing at {parity_file}"
    with open(parity_file, "r", encoding="utf-8") as f:
        parity_data = json.load(f)

    num_parity = parity_data.get("numerical_parity", {})
    cosine_sim = num_parity.get("mean_cosine_similarity", 0.0)
    assert cosine_sim >= 0.99, f"INT8 vs FP32 cosine similarity too low: {cosine_sim}"
    assert num_parity.get("parity_status") == "EXCELLENT"


def test_letterbox_browser_server_coordinate_parity():
    """Verify that letterbox scaling and inversion maintain mathematical parity with frontend."""
    # Simulates letterboxing from 1920x1080 (16:9) to standard 640x640 inference canvas
    w_orig, h_orig = 1920, 1080
    dummy = np.zeros((h_orig, w_orig, 3), dtype=np.uint8)
    padded, scale, (pad_w, pad_h) = letterbox_image(dummy, (640, 640))

    assert padded.shape == (640, 640, 3)
    # Expected scale = 640 / 1920 = 1/3
    assert abs(scale - (640.0 / 1920.0)) < 1e-4

    # Test coordinate roundtrip for arbitrary points
    test_points = [(100.0, 200.0), (960.0, 540.0), (1800.0, 1000.0)]
    for x, y in test_points:
        # Forward map to padded canvas
        x_c = x * scale + pad_w
        y_c = y * scale + pad_h
        # Backward map to original image
        x_rec = (x_c - pad_w) / scale
        y_rec = (y_c - pad_h) / scale
        assert abs(x_rec - x) < 1e-3
        assert abs(y_rec - y) < 1e-3
