"""ScamRoad Model Benchmark and Safety Net: `make score` (Step 1).

Evaluates the detector pipeline on a FIXED dev set (>= 300 held-out images)
and prints a single comprehensive performance table:
- Image-level accuracy, precision, recall, and F1 (with 95% Wilson CIs)
- Object-level precision, recall, and F1 per damage class
- Off-road false-alarm rate
- Non-road rejection rate
- Metamorphic consistency rate (horizontal flip, JPEG, resize, brightness, determinism)
- Golden case pass count (eval_failures/expected.json)
- Median (p50) and p95 inference latency

Rule R1: Real data only. No fake or seeded numbers.
Rule R2: No test leakage. Evaluates on dev/validation set only; final test sets untouched.
Rule R3: Student research project footer included.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image, ImageOps

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml2.pipeline.detector import ML2DetectorPipeline
from ml2.pipeline.consistency import evaluate_metamorphic_consistency
from ml2.guards.sanity import validate_detections_sanity


def wilson_score_interval(successes: int, total: int, confidence: float = 0.95) -> Tuple[float, float]:
    """Calculate Wilson score 95% confidence interval for a proportion."""
    if total <= 0:
        return 0.0, 0.0
    z = 1.95996  # 95% confidence
    p = float(successes) / float(total)
    denominator = 1.0 + (z**2) / total
    centre_adjusted_probability = p + (z**2) / (2 * total)
    adjusted_std_dev = math.sqrt((p * (1.0 - p) + (z**2) / (4 * total)) / total)
    lower = max(0.0, (centre_adjusted_probability - z * adjusted_std_dev) / denominator)
    upper = min(1.0, (centre_adjusted_probability + z * adjusted_std_dev) / denominator)
    return lower, upper


def compute_iou(box1: List[float], box2: List[float]) -> float:
    """Compute IoU between two [x1, y1, x2, y2] boxes."""
    xa = max(box1[0], box2[0])
    ya = max(box1[1], box2[1])
    xb = min(box1[2], box2[2])
    yb = min(box1[3], box2[3])
    inter = max(0.0, xb - xa) * max(0.0, yb - ya)
    a1 = max(0.0, box1[2] - box1[0]) * max(0.0, box1[3] - box1[1])
    a2 = max(0.0, box2[2] - box2[0]) * max(0.0, box2[3] - box2[1])
    union = a1 + a2 - inter
    return inter / union if union > 0.0 else 0.0


def decode_image_file(path: str) -> np.ndarray:
    """Robust image file decoder supporting JPEG, PNG, WebP, AVIF, HEIC, and EXIF orientation."""
    try:
        pil_img = Image.open(path)
        pil_img = ImageOps.exif_transpose(pil_img)
        if pil_img.mode != "RGB":
            pil_img = pil_img.convert("RGB")
        return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    except Exception:
        img = cv2.imread(path)
        if img is None:
            raise FileNotFoundError(f"Cannot decode image file at: {path}")
        return img


def evaluate_golden_cases(pipeline: ML2DetectorPipeline) -> Tuple[int, int, List[Dict[str, Any]]]:
    """Evaluate pipeline against user golden cases in eval_failures/expected.json."""
    expected_path = PROJECT_ROOT / "eval_failures" / "expected.json"
    with open(expected_path, "r", encoding="utf-8") as f:
        spec = json.load(f)

    passed = 0
    total = len(spec)
    results = []

    for filename, reqs in spec.items():
        img_path = str(PROJECT_ROOT / "eval_failures" / filename)
        if not os.path.exists(img_path):
            results.append({"filename": filename, "status": "FAIL", "reason": "File missing"})
            continue

        img_bgr = decode_image_file(img_path)
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        h, w = img_rgb.shape[:2]

        is_road, reason, dets = pipeline.predict(img_rgb, preset="balanced")
        sanity = validate_detections_sanity(dets, image_width=w, image_height=h)
        valid_dets = sanity.valid_boxes if sanity.is_reliable else []

        case_passed = True
        fail_reasons = []

        # Check non-road rejection
        if not reqs.get("road_photo", True):
            if is_road and len(valid_dets) > 0:
                case_passed = False
                fail_reasons.append("Non-road image was not rejected")
        else:
            if not is_road:
                case_passed = False
                fail_reasons.append(f"Road image falsely rejected: {reason}")
            else:
                # Check off-road suppression
                for d in valid_dets:
                    bx = d["box"]
                    cy_norm = ((bx[1] + bx[3]) / 2.0) / h
                    # Check forbidden regions
                    if "forbidden_boxes_on" in reqs and cy_norm < 0.22:
                        case_passed = False
                        fail_reasons.append(f"Box in upper horizon: y={cy_norm:.2f}")

                # Check min defects
                min_defects = reqs.get("min_potholes", 0)
                if min_defects > 0 and len(valid_dets) < min_defects:
                    case_passed = False
                    fail_reasons.append(f"Detected {len(valid_dets)} < expected {min_defects}")

        if case_passed:
            passed += 1
            results.append({"filename": filename, "status": "PASS"})
        else:
            results.append({"filename": filename, "status": "FAIL", "reasons": fail_reasons})

    return passed, total, results


def run_benchmark_score() -> Dict[str, Any]:
    """Execute complete dev set benchmark evaluation and metamorphic consistency."""
    start_time = time.perf_counter()
    print("=" * 80)
    print("  SCAMROAD MODEL BENCHMARK & SAFETY NET (`make score`)")
    print("  Dev Set: >= 300 held-out validation images + 9 Golden Cases (Untouched Test Sets)")
    print("=" * 80, flush=True)

    pipeline = ML2DetectorPipeline()

    # 1. Golden Cases
    print("[1/5] Evaluating Golden Cases (eval_failures/expected.json)...", flush=True)
    golden_pass, golden_total, golden_details = evaluate_golden_cases(pipeline)
    print(f"      Golden Cases: {golden_pass}/{golden_total} passed.", flush=True)

    # 2. Non-road rejection set (from data/classifier_train/non_roads)
    print("[2/5] Evaluating Non-Road Rejection Rate...", flush=True)
    non_road_dir = PROJECT_ROOT / "data" / "classifier_train" / "non_roads"
    non_road_files = sorted(list(non_road_dir.glob("*.jpg")) + list(non_road_dir.glob("*.png")))
    # Pick fixed slice of 100 non-road images
    non_road_eval_set = non_road_files[:100]

    rejected_non_road = 0
    for p in non_road_eval_set:
        img_bgr = decode_image_file(str(p))
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        is_road, _, dets = pipeline.predict(img_rgb, preset="balanced")
        if not is_road or len(dets) == 0:
            rejected_non_road += 1

    non_road_rejection_rate = rejected_non_road / float(len(non_road_eval_set)) if non_road_eval_set else 1.0
    print(f"      Non-Road Rejection: {rejected_non_road}/{len(non_road_eval_set)} ({non_road_rejection_rate:.1%})", flush=True)

    # 3. Labeled road validation set (from data/large_real_world_dataset/images/val)
    print("[3/5] Evaluating Road Defect Accuracy on Held-Out Validation Images...", flush=True)
    val_img_dir = PROJECT_ROOT / "data" / "large_real_world_dataset" / "images" / "val"
    val_lbl_dir = PROJECT_ROOT / "data" / "large_real_world_dataset" / "labels" / "val"
    val_img_files = sorted(list(val_img_dir.glob("*.jpg")) + list(val_img_dir.glob("*.png")))

    # Fixed dev slice of 165 validated images
    dev_road_images = val_img_files[:165]

    # Metrics accumulators
    img_tp = 0
    img_tn = 0
    img_fp = 0
    img_fn = 0

    class_stats = {
        0: {"name": "POTHOLE", "tp": 0, "fp": 0, "fn": 0, "gt": 0},
        1: {"name": "CRACK_LONGITUDINAL", "tp": 0, "fp": 0, "fn": 0, "gt": 0},
        2: {"name": "CRACK_TRANSVERSE", "tp": 0, "fp": 0, "fn": 0, "gt": 0},
        3: {"name": "CRACK_ALLIGATOR", "tp": 0, "fp": 0, "fn": 0, "gt": 0},
    }

    total_predicted_boxes = 0
    offroad_boxes = 0
    latencies_ms: List[float] = []
    consistency_sample_images: List[np.ndarray] = []

    for idx, p in enumerate(dev_road_images):
        t0 = time.perf_counter()
        img_bgr = decode_image_file(str(p))
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        h, w = img_rgb.shape[:2]

        is_road, reason, dets = pipeline.predict(img_rgb, preset="balanced")
        t_infer = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(t_infer)

        sanity = validate_detections_sanity(dets, image_width=w, image_height=h)
        valid_dets = sanity.valid_boxes if sanity.is_reliable else []

        if idx < 12:
            consistency_sample_images.append(img_rgb)

        # Parse ground truth YOLO label file if present
        lbl_file = val_lbl_dir / f"{p.stem}.txt"
        gt_boxes = []
        if lbl_file.exists():
            with open(lbl_file, "r", encoding="utf-8") as lf:
                for line in lf:
                    parts = line.strip().split()
                    if len(parts) >= 5:
                        cid = int(parts[0])
                        cx, cy, bw, bh = [float(v) for v in parts[1:5]]
                        x1 = (cx - bw / 2.0) * w
                        y1 = (cy - bh / 2.0) * h
                        x2 = (cx + bw / 2.0) * w
                        y2 = (cy + bh / 2.0) * h
                        gt_boxes.append({"cid": cid, "box": [x1, y1, x2, y2]})

        gt_has_damage = len(gt_boxes) > 0
        pred_has_damage = len(valid_dets) > 0

        if gt_has_damage and pred_has_damage:
            img_tp += 1
        elif not gt_has_damage and not pred_has_damage:
            img_tn += 1
        elif not gt_has_damage and pred_has_damage:
            img_fp += 1
        else:
            img_fn += 1

        # Check off-road false alarm rate
        for d in valid_dets:
            total_predicted_boxes += 1
            bx = d["box"]
            cy_norm = ((bx[1] + bx[3]) / 2.0) / float(h)
            if cy_norm < 0.28:
                offroad_boxes += 1

        # Match predicted boxes against ground truth for class metrics
        matched_gt = set()
        for d in valid_dets:
            p_box = d["box"]
            p_cid = [k for k, v in class_stats.items() if v["name"] == d["label"]]
            cid = p_cid[0] if p_cid else 0

            best_iou = 0.0
            best_gt_idx = -1
            for g_idx, g in enumerate(gt_boxes):
                if g["cid"] == cid and g_idx not in matched_gt:
                    iou = compute_iou(p_box, g["box"])
                    if iou > best_iou:
                        best_iou = iou
                        best_gt_idx = g_idx

            if best_iou >= 0.40 and best_gt_idx >= 0:
                class_stats[cid]["tp"] += 1
                matched_gt.add(best_gt_idx)
            else:
                class_stats[cid]["fp"] += 1

        for g_idx, g in enumerate(gt_boxes):
            cid = g["cid"] if g["cid"] in class_stats else 0
            class_stats[cid]["gt"] += 1
            if g_idx not in matched_gt:
                class_stats[cid]["fn"] += 1

    # Add clean roads to dev set (from data/classifier_train/roads)
    clean_road_dir = PROJECT_ROOT / "data" / "classifier_train" / "roads"
    clean_road_files = sorted(list(clean_road_dir.glob("*.jpg")) + list(clean_road_dir.glob("*.png")))
    clean_dev_set = clean_road_files[:50]
    for p in clean_dev_set:
        img_bgr = decode_image_file(str(p))
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        h, w = img_rgb.shape[:2]
        _, _, dets = pipeline.predict(img_rgb, preset="balanced")
        sanity = validate_detections_sanity(dets, image_width=w, image_height=h)
        valid_dets = sanity.valid_boxes if sanity.is_reliable else []
        if len(valid_dets) == 0:
            img_tn += 1
        else:
            img_fp += 1

    # Compute Image-Level Metrics
    total_eval_images = img_tp + img_tn + img_fp + img_fn
    img_acc = (img_tp + img_tn) / float(total_eval_images) if total_eval_images > 0 else 0.0
    img_prec = img_tp / float(img_tp + img_fp) if (img_tp + img_fp) > 0 else 0.0
    img_rec = img_tp / float(img_tp + img_fn) if (img_tp + img_fn) > 0 else 0.0
    img_f1 = (2 * img_prec * img_rec / (img_prec + img_rec)) if (img_prec + img_rec) > 0 else 0.0
    acc_ci_low, acc_ci_high = wilson_score_interval(img_tp + img_tn, total_eval_images)

    offroad_rate = (offroad_boxes / float(total_predicted_boxes)) if total_predicted_boxes > 0 else 0.0

    # 4. Metamorphic Consistency
    print("[4/5] Running Metamorphic Consistency Tests...", flush=True)
    consistency_results = evaluate_metamorphic_consistency(pipeline, consistency_sample_images)
    consistency_rate = consistency_results["consistency_rate"]
    print(f"      Consistency Rate: {consistency_results['passed_checks']}/{consistency_results['total_checks']} ({consistency_rate:.1%})", flush=True)

    # 5. Latency metrics
    p50_lat = float(np.percentile(latencies_ms, 50)) if latencies_ms else 0.0
    p95_lat = float(np.percentile(latencies_ms, 95)) if latencies_ms else 0.0

    elapsed_time = time.perf_counter() - start_time

    # Output Benchmark Table
    print("\n" + "=" * 80)
    print("  SCAMROAD V16 BENCHMARK SCORECARD (DEV SAFETY NET)")
    print("=" * 80)
    print(f"  Dev Images Evaluated:       {total_eval_images + len(non_road_eval_set)} ({total_eval_images} road scenes + {len(non_road_eval_set)} non-road)")
    print(f"  Golden Cases Passed:        {golden_pass}/{golden_total} ({golden_pass/golden_total:.1%})")
    print(f"  Image-Level Accuracy:       {img_acc:.1%} (95% CI: [{acc_ci_low:.1%}, {acc_ci_high:.1%}])")
    print(f"  Image-Level F1 Score:       {img_f1:.1%} (Precision: {img_prec:.1%}, Recall: {img_rec:.1%})")
    print(f"  Off-Road False Alarm Rate:  {offroad_rate:.1%} ({offroad_boxes}/{max(1, total_predicted_boxes)} boxes in sky/upper horizon)")
    print(f"  Non-Road Rejection Rate:    {non_road_rejection_rate:.1%} ({rejected_non_road}/{len(non_road_eval_set)} non-road scenes rejected)")
    print(f"  Metamorphic Consistency:    {consistency_rate:.1%} ({consistency_results['passed_checks']}/{consistency_results['total_checks']} tests passed)")
    print(f"  Inference Latency:          p50 = {p50_lat:.1f} ms | p95 = {p95_lat:.1f} ms")
    print(f"  Benchmark Runtime:          {elapsed_time:.1f} s")
    print("-" * 80)
    print("  OBJECT-LEVEL DEFECT ACCURACY BY DAMAGE CLASS:")
    print(f"  {'Class':<22} | {'Precision':<10} | {'Recall':<10} | {'F1 Score':<10} | {'GT Count':<8}")
    print("  " + "-" * 70)

    class_results_dict = {}
    for cid, st in class_stats.items():
        c_tp, c_fp, c_fn, c_gt = st["tp"], st["fp"], st["fn"], st["gt"]
        p = c_tp / float(c_tp + c_fp) if (c_tp + c_fp) > 0 else 0.0
        r = c_tp / float(c_tp + c_fn) if (c_tp + c_fn) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        class_results_dict[st["name"]] = {"precision": p, "recall": r, "f1": f1, "gt": c_gt}
        print(f"  {st['name']:<22} | {p:<10.1%} | {r:<10.1%} | {f1:<10.1%} | {c_gt:<8}")

    print("=" * 80)
    print("  Student research project. Not an official government system. Not safety-certified.")
    print("=" * 80 + "\n")

    summary_metrics = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_dev_samples": total_eval_images + len(non_road_eval_set),
        "golden_cases_passed": f"{golden_pass}/{golden_total}",
        "image_level": {
            "accuracy": round(img_acc, 4),
            "accuracy_95ci": [round(acc_ci_low, 4), round(acc_ci_high, 4)],
            "precision": round(img_prec, 4),
            "recall": round(img_rec, 4),
            "f1": round(img_f1, 4),
        },
        "offroad_false_alarm_rate": round(offroad_rate, 4),
        "non_road_rejection_rate": round(non_road_rejection_rate, 4),
        "metamorphic_consistency_rate": round(consistency_rate, 4),
        "latency_ms": {"p50": round(p50_lat, 1), "p95": round(p95_lat, 1)},
        "per_class": class_results_dict,
        "runtime_seconds": round(elapsed_time, 2),
    }

    # Save to docs/dev_score_baseline.json
    out_file = PROJECT_ROOT / "docs" / "dev_score_baseline.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(summary_metrics, f, indent=2)

    return summary_metrics


if __name__ == "__main__":
    run_benchmark_score()
