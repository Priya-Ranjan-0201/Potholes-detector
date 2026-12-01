"""Structured Output Formatter and Severity Config (Stage I).

Conforms strictly to Prompt v16 Step 3 Stage I:
- Output fields:
  - road_photo: bool
  - quality_flags: Dict[str, Any] (darkness, overexposure, blur, dimensions)
  - defects: List[Dict[str, Any]] with {class, box, confidence, on_road, area_pct, severity, score}
  - counts_per_class: Dict[str, int]
  - uncertain: List[Dict[str, Any]] (detections falling in uncertainty margin e.g. [0.20, 0.35))
  - summary_sentence: str
  - model_version: str
  - input_hash: str
  - preset: str
- Severity uses relative area % of the image and defect class only (NO centimeters, NO fake depth).
- Provides backwards-compatible 3-tuple iteration: `(road_photo, rejection_reason, defects)`
  allowing legacy callers to unpack without code changes.
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, Iterator, List, Optional, Tuple


CLASS_HAZARD_BASE: Dict[str, float] = {
    "POTHOLE": 48.0,
    "CRACK_ALLIGATOR": 40.0,
    "CRACK_TRANSVERSE": 26.0,
    "CRACK_LONGITUDINAL": 20.0,
}


def compute_relative_severity(class_name: str, area_pct: float) -> Tuple[str, int]:
    """Computes transparent defect severity based strictly on relative area % and defect class.

    Severity Levels:
    - Low: score < 30 (small isolated hairline cracks or surface blemish)
    - Moderate: 30 <= score < 55 (moderate cracks or minor pothole)
    - High: 55 <= score < 75 (pothole or wide alligator crack cluster)
    - Critical: score >= 75 (extensive pothole cavity or extensive fatigue cracking)

    Never claims depth or physical centimeters without 3D LiDAR/stereo ground truth.
    """
    base_hazard = CLASS_HAZARD_BASE.get(class_name.upper(), 30.0)
    # Area scaling: 0.1% area -> 0.8x, 1.0% area -> 1.1x, 5.0% area -> 1.6x
    area_multiplier = min(1.75, max(0.75, 0.75 + (area_pct * 0.18)))
    raw_score = base_hazard * area_multiplier
    score = int(round(min(100.0, max(5.0, raw_score))))

    if score >= 75:
        level = "Critical"
    elif score >= 55:
        level = "High"
    elif score >= 30:
        level = "Moderate"
    else:
        level = "Low"

    return level, score


class PipelineResult:
    """Structured result object conforming to Step 3 Stage I."""

    def __init__(
        self,
        road_photo: bool,
        rejection_reason: str,
        quality_flags: Dict[str, Any],
        defects: List[Dict[str, Any]],
        uncertain: List[Dict[str, Any]],
        counts_per_class: Dict[str, int],
        summary_sentence: str,
        model_version: str,
        input_hash: str,
        preset: str,
        unreliable_reason: Optional[str] = None,
    ):
        self.road_photo = road_photo
        self.rejection_reason = rejection_reason
        self.quality_flags = quality_flags
        self.defects = defects
        self.uncertain = uncertain
        self.counts_per_class = counts_per_class
        self.summary_sentence = summary_sentence
        self.model_version = model_version
        self.input_hash = input_hash
        self.preset = preset
        self.unreliable_reason = unreliable_reason

    def __iter__(self) -> Iterator[Any]:
        """Backwards compatibility for legacy tuple unpacking: (road_photo, reason, defects)."""
        yield self.road_photo
        yield self.rejection_reason
        yield self.defects

    def __getitem__(self, index: int) -> Any:
        return [self.road_photo, self.rejection_reason, self.defects][index]

    def to_dict(self) -> Dict[str, Any]:
        """Convert structured result to serializable dict."""
        return {
            "road_photo": self.road_photo,
            "rejection_reason": self.rejection_reason,
            "quality_flags": self.quality_flags,
            "defects": self.defects,
            "uncertain": self.uncertain,
            "counts_per_class": self.counts_per_class,
            "summary_sentence": self.summary_sentence,
            "model_version": self.model_version,
            "input_hash": self.input_hash,
            "preset": self.preset,
            "unreliable_reason": self.unreliable_reason,
        }


def format_pipeline_output(
    is_road: bool,
    rejection_reason: str,
    raw_detections: List[Dict[str, Any]],
    uncertain_detections: List[Dict[str, Any]],
    img_bytes: Optional[bytes] = None,
    quality_flags: Optional[Dict[str, Any]] = None,
    preset: str = "balanced",
    model_version: str = "ML2-YOLO11-v16",
    img_width: int = 640,
    img_height: int = 640,
) -> PipelineResult:
    """Format validated detections into structured PipelineResult."""
    if quality_flags is None:
        quality_flags = {"dimensions": (img_width, img_height)}

    input_hash = hashlib.sha256(img_bytes).hexdigest() if img_bytes else "unknown"

    if not is_road:
        return PipelineResult(
            road_photo=False,
            rejection_reason=rejection_reason,
            quality_flags=quality_flags,
            defects=[],
            uncertain=[],
            counts_per_class={"POTHOLE": 0, "CRACK_LONGITUDINAL": 0, "CRACK_TRANSVERSE": 0, "CRACK_ALLIGATOR": 0},
            summary_sentence=f"Non-road image: {rejection_reason}",
            model_version=model_version,
            input_hash=input_hash,
            preset=preset,
        )

    # Process defects and compute area % and relative severity
    formatted_defects: List[Dict[str, Any]] = []
    counts: Dict[str, int] = {
        "POTHOLE": 0,
        "CRACK_LONGITUDINAL": 0,
        "CRACK_TRANSVERSE": 0,
        "CRACK_ALLIGATOR": 0,
    }

    img_area = float(max(1, img_width * img_height))

    for d in raw_detections:
        bx = d.get("box", [0.0, 0.0, 0.0, 0.0])
        bw = max(0.0, bx[2] - bx[0])
        bh = max(0.0, bx[3] - bx[1])
        box_area = bw * bh
        area_pct = round((box_area / img_area) * 100.0, 2)
        cls_name = d.get("label", "POTHOLE")

        severity_level, severity_score = compute_relative_severity(cls_name, area_pct)

        defect_entry = {
            "class": cls_name,
            "label": cls_name,
            "box": [round(c, 1) for c in bx],
            "confidence": round(float(d.get("conf", 0.0)), 3),
            "conf": round(float(d.get("conf", 0.0)), 3),
            "on_road": True,
            "area_pct": area_pct,
            "severity": severity_level,
            "score": severity_score,
        }
        formatted_defects.append(defect_entry)
        counts[cls_name] = counts.get(cls_name, 0) + 1

    # Generate factual summary sentence
    total = len(formatted_defects)
    if total == 0:
        summary = "Road surface inspected: no significant distress detected."
    else:
        parts = []
        for cname, cnt in counts.items():
            if cnt > 0:
                parts.append(f"{cnt} {cname.lower().replace('_', ' ')}{'s' if cnt > 1 else ''}")
        summary = f"Detected {', '.join(parts)} on road pavement."

    return PipelineResult(
        road_photo=True,
        rejection_reason="ok",
        quality_flags=quality_flags,
        defects=formatted_defects,
        uncertain=uncertain_detections,
        counts_per_class=counts,
        summary_sentence=summary,
        model_version=model_version,
        input_hash=input_hash,
        preset=preset,
    )
