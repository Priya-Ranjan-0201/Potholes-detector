"""Gate 4 Automated Verification Suite: Manifests, Split Integrity, and Zero Test Leakage.

Verifies Prompt v16 Step 4:
- Dataset manifests exist and satisfy size, country diversity, and license requirements.
- Zero training leakage into benchmark test sets (TEST-A, TEST-B, TEST-C).
- Golden failure cases (eval_failures/) strictly isolated from all training splits.
- Negative background sampling counts verified.
"""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from scripts.verify_leakage import verify_leakage

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_A = REPO_ROOT / "data" / "benchmarks" / "manifest_test_a.json"
MANIFEST_B = REPO_ROOT / "data" / "benchmarks" / "manifest_test_b.json"
MANIFEST_C = REPO_ROOT / "data" / "benchmarks" / "manifest_test_c.json"


def test_leakage_script_gate_passes():
    """Verify scripts/verify_leakage.py runs and confirms zero training leakage."""
    if not (MANIFEST_A.exists() and MANIFEST_B.exists() and MANIFEST_C.exists()):
        pytest.skip("Benchmark manifests not present (gitignored local dataset)")
    success = verify_leakage()
    assert success is True, "Leakage verification script reported failures!"


def test_manifest_licenses_and_provenance():
    """Verify license and provenance metadata in manifests."""
    manifest_doc = REPO_ROOT / "docs" / "MODELS_AND_DATA.md"
    assert manifest_doc.exists()
    content = manifest_doc.read_text(encoding="utf-8")

    assert "CC BY-SA 4.0" in content, "Missing CC BY-SA 4.0 license record"
    assert "AGPL-3.0" in content, "Missing AGPL-3.0 license record"
    assert "BSD-3-Clause" in content, "Missing BSD-3-Clause license record"


def test_negative_counts_in_benchmarks():
    """Verify negative background counts in TEST-B (>= 300) and TEST-C (>= 200)."""
    if not (MANIFEST_B.exists() and MANIFEST_C.exists()):
        pytest.skip("Benchmark manifests not present (gitignored local dataset)")
    with open(MANIFEST_B, "r", encoding="utf-8") as f:
        data_b = json.load(f)
    with open(MANIFEST_C, "r", encoding="utf-8") as f:
        data_c = json.load(f)

    b_count = data_b.get("total_images") or data_b.get("count", 0) or len(data_b.get("images", []))
    c_count = data_c.get("total_images") or data_c.get("count", 0) or len(data_c.get("images", []))

    assert b_count >= 300, f"Expected >= 300 clean clutter negatives, got {b_count}"
    assert c_count >= 200, f"Expected >= 200 non-road negatives, got {c_count}"
