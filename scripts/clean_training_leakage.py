"""Script to clean and purge any test set leakage or golden case leaks from training splits.

Enforces Rule R2 (Zero Test Leakage) and Step 4 Gate requirement:
- Golden cases (eval_failures/) must NEVER exist in any training split.
- Benchmark test images (TEST-A, TEST-B, TEST-C) must NEVER exist in any training split.
"""

import hashlib
from pathlib import Path
from typing import Dict, Set

REPO_ROOT = Path(__file__).resolve().parent.parent

TEST_DIRS = [
    REPO_ROOT / "eval_failures",
    REPO_ROOT / "data" / "benchmarks" / "test_a_multisource" / "images",
    REPO_ROOT / "data" / "benchmarks" / "test_b_clutter",
    REPO_ROOT / "data" / "benchmarks" / "test_c_non_road",
]

TRAIN_DIRS = [
    REPO_ROOT / "data" / "sample" / "splits" / "images" / "train",
    REPO_ROOT / "data" / "large_real_world_dataset" / "images" / "train",
    REPO_ROOT / "data" / "real_world_dataset" / "images" / "train",
    REPO_ROOT / "data" / "classifier_train" / "roads",
    REPO_ROOT / "data" / "classifier_train" / "non_roads",
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main():
    print("Collecting all benchmark and golden set SHA-256 hashes...")
    forbidden_hashes: Dict[str, Path] = {}
    forbidden_names: Set[str] = set()

    for tdir in TEST_DIRS:
        if not tdir.exists():
            continue
        for f in tdir.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif"):
                h = sha256_file(f)
                forbidden_hashes[h] = f
                if tdir.name == "eval_failures":
                    forbidden_names.add(f.name)

    print(f"Collected {len(forbidden_hashes)} forbidden benchmark/golden hashes.")

    purged_count = 0
    for tr_dir in TRAIN_DIRS:
        if not tr_dir.exists():
            continue
        for tr_file in list(tr_dir.rglob("*")):
            if tr_file.is_file() and tr_file.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif"):
                h = sha256_file(tr_file)
                if h in forbidden_hashes or tr_file.name in forbidden_names:
                    print(f"Purging leaked training file: {tr_file.relative_to(REPO_ROOT)} (matches {forbidden_hashes.get(h, 'name-match')})")
                    tr_file.unlink()
                    purged_count += 1
                    # Also check matching label file if in a YOLO split
                    label_path = tr_dir.parent.parent / "labels" / "train" / f"{tr_file.stem}.txt"
                    if label_path.exists():
                        print(f"  Removing associated label: {label_path.relative_to(REPO_ROOT)}")
                        label_path.unlink()

    print(f"\nPurge completed: {purged_count} leaked files removed from training splits.")


if __name__ == "__main__":
    main()
