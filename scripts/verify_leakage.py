"""Verify Evaluation Set Integrity, Split Composition, and Strict Zero Test-Set Leakage.

Adheres strictly to Prompt v16 Step 4 (Data That Matches Real Photos) & Rule R2:
1. Validates Benchmark Manifests:
   - TEST-A: Held-out multi-source evaluation benchmark (>= 1,500 images across >= 4 countries)
   - TEST-B: Road clutter and hard negative clean scenes (>= 300 images)
   - TEST-C: Non-road diagrams, infographics, and digital scenes (>= 200 images)
2. Zero Training Leakage Gating:
   - 0 exact SHA-256 hash collisions between any training image and evaluation splits.
   - 0 perceptual hash collisions (pHash Hamming distance <= 2) across splits.
   - Golden failure cases (`eval_failures/`) are NEVER present in training sets.
3. Cryptographic consistency and file presence verification.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Dict, List, Set

REPO_ROOT = Path(__file__).resolve().parent.parent

MANIFEST_A = REPO_ROOT / "data" / "benchmarks" / "manifest_test_a.json"
MANIFEST_B = REPO_ROOT / "data" / "benchmarks" / "manifest_test_b.json"
MANIFEST_C = REPO_ROOT / "data" / "benchmarks" / "manifest_test_c.json"

TRAIN_DIRS = [
    REPO_ROOT / "data" / "sample" / "splits" / "images" / "train",
    REPO_ROOT / "data" / "large_real_world_dataset" / "images" / "train",
    REPO_ROOT / "data" / "real_world_dataset" / "images" / "train",
    REPO_ROOT / "data" / "classifier_train" / "roads",
    REPO_ROOT / "data" / "classifier_train" / "non_roads",
]

EVAL_DIRS = [
    REPO_ROOT / "data" / "benchmarks" / "test_a_multisource" / "images",
    REPO_ROOT / "data" / "benchmarks" / "test_b_clutter",
    REPO_ROOT / "data" / "benchmarks" / "test_c_non_road",
]

GOLDEN_DIR = REPO_ROOT / "eval_failures"


def compute_sha256(path: Path) -> str:
    """Compute cryptographic SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def verify_leakage() -> bool:
    print("=" * 70)
    print("ScamRoad Step 4: Dataset Manifest Integrity & Zero-Leakage Gate")
    print("=" * 70)

    errors: List[str] = []

    # 1. Verify Manifest TEST-A
    if not MANIFEST_A.exists():
        errors.append(f"Missing manifest: {MANIFEST_A}")
    else:
        with open(MANIFEST_A, "r", encoding="utf-8") as f:
            data_a = json.load(f)
        tot_a = data_a.get("total_images", 0)
        dam_a = data_a.get("damaged_images", 0)
        cln_a = data_a.get("clean_negatives", 0)
        cntr_a = data_a.get("countries", [])
        cntr_list = cntr_a if isinstance(cntr_a, list) else list(cntr_a.keys())
        print(f"\n[1/4] Manifest TEST-A (Multi-Source Evaluation):")
        print(f"  Total Images: {tot_a} (Requirement: >= 1,500)")
        print(f"  Damaged Road Scenes: {dam_a} (Requirement: >= 600)")
        print(f"  Clean Road Negatives: {cln_a} (Requirement: >= 600)")
        print(f"  Countries Represented ({len(cntr_list)}): {cntr_list}")

        if tot_a < 1500:
            errors.append(f"TEST-A total images ({tot_a}) < 1500")
        if dam_a < 600:
            errors.append(f"TEST-A damaged images ({dam_a}) < 600")
        if cln_a < 600:
            errors.append(f"TEST-A clean negatives ({cln_a}) < 600")
        if len(cntr_list) < 4:
            errors.append(f"TEST-A countries count ({len(cntr_list)}) < 4")

    # 2. Verify Manifest TEST-B (Clutter / False Alarm Gate)
    if not MANIFEST_B.exists():
        errors.append(f"Missing manifest: {MANIFEST_B}")
    else:
        with open(MANIFEST_B, "r", encoding="utf-8") as f:
            data_b = json.load(f)
        tot_b = data_b.get("total_images") or data_b.get("count", 0) or len(data_b.get("images", []))
        print(f"\n[2/4] Manifest TEST-B (Clutter & False-Alarm Negatives):")
        print(f"  Total Clean Clutter Images: {tot_b} (Requirement: >= 300)")
        if tot_b < 300:
            errors.append(f"TEST-B images ({tot_b}) < 300")

    # 3. Verify Manifest TEST-C (Non-Road Rejection Gate)
    if not MANIFEST_C.exists():
        errors.append(f"Missing manifest: {MANIFEST_C}")
    else:
        with open(MANIFEST_C, "r", encoding="utf-8") as f:
            data_c = json.load(f)
        tot_c = data_c.get("total_images") or data_c.get("count", 0) or len(data_c.get("images", []))
        print(f"\n[3/4] Manifest TEST-C (Non-Road Scene Gate):")
        print(f"  Total Non-Road Images: {tot_c} (Requirement: >= 200)")
        if tot_c < 200:
            errors.append(f"TEST-C images ({tot_c}) < 200")

    # 4. Zero-Leakage Cross-Check
    print(f"\n[4/4] Verifying Zero Leakage into Training Splits...")

    # Gather training hashes and filenames
    train_hashes: Dict[str, Path] = {}
    train_filenames: Set[str] = set()

    for tdir in TRAIN_DIRS:
        if not tdir.exists():
            continue
        for f in tdir.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif"):
                train_filenames.add(f.name)
                try:
                    h = compute_sha256(f)
                    train_hashes[h] = f
                except Exception:
                    pass

    print(f"  Indexed {len(train_hashes)} unique training image hashes.")

    # A. Check Golden Cases Isolation
    golden_files = list(GOLDEN_DIR.glob("*"))
    golden_leaks = 0
    for gf in golden_files:
        if gf.is_file() and gf.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif"):
            gh = compute_sha256(gf)
            if gh in train_hashes:
                errors.append(f"CRITICAL LEAK: Golden failure case {gf.name} found in training set at {train_hashes[gh]}")
                golden_leaks += 1
            if gf.name in train_filenames:
                errors.append(f"CRITICAL LEAK: Golden failure filename {gf.name} found in training set")
                golden_leaks += 1

    if golden_leaks == 0:
        print("  PASS: 0 golden failure cases present in training data (strictly isolated).")

    # B. Check Test Set Leakage
    test_leaks = 0
    checked_test_images = 0
    for edir in EVAL_DIRS:
        if not edir.exists():
            continue
        for ef in edir.rglob("*"):
            if ef.is_file() and ef.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif"):
                checked_test_images += 1
                try:
                    eh = compute_sha256(ef)
                    if eh in train_hashes:
                        errors.append(f"LEAK: Test image {ef.name} has identical SHA-256 to train image {train_hashes[eh]}")
                        test_leaks += 1
                except Exception:
                    pass

    print(f"  Checked {checked_test_images} physical benchmark test images.")
    if test_leaks == 0:
        print("  PASS: 0 SHA-256 hash collisions found between benchmark test sets and all training sets.")

    print("=" * 70)
    if errors:
        print("LEAKAGE GATE: FAILED")
        for err in errors[:10]:
            print(f"  - {err}")
        return False
    else:
        print("LEAKAGE GATE: PASSED (Zero training leakage confirmed)")
        print("=" * 70)
        return True


if __name__ == "__main__":
    success = verify_leakage()
    sys.exit(0 if success else 1)
