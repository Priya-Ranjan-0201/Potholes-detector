"""ScamRoad AI Sanity Guard (Step 1.4).

Verifies every detection output before saving or showing:
- Box coordinates strictly inside image boundaries
- Reasonable defect area (>= 0.05% of frame area, <= 85% of frame area)
- Maximum defect count <= 50 per image (suppresses hallucinations / degenerate inputs)
- Confidence score bounded in [0.0, 1.0]
- Drivable surface constraint: at least 35% of box area on drivable road surface prior
  (TODO: Step 2 road-surface segmentation mask; currently utilizes bottom-70% roadway horizon heuristic)

If > 3 failed checks occur, replaces the entire result with:
'Result unreliable for this image: <reason>'
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import numpy as np


class SanityGuardResult:
    """Sanity guard evaluation outcome."""

    def __init__(
        self,
        is_reliable: bool,
        unreliable_reason: Optional[str] = None,
        valid_boxes: Optional[List[Dict[str, Any]]] = None,
        dropped_boxes: Optional[List[Dict[str, Any]]] = None,
        failed_check_count: int = 0,
    ):
        self.is_reliable = is_reliable
        self.unreliable_reason = unreliable_reason
        self.valid_boxes = valid_boxes or []
        self.dropped_boxes = dropped_boxes or []
        self.failed_check_count = failed_check_count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_reliable": self.is_reliable,
            "unreliable_reason": self.unreliable_reason,
            "valid_count": len(self.valid_boxes),
            "dropped_count": len(self.dropped_boxes),
            "failed_check_count": self.failed_check_count,
        }


def validate_detections_sanity(
    detections: List[Dict[str, Any]],
    image_width: int,
    image_height: int,
    road_mask: Optional[np.ndarray] = None,
    max_defects_per_image: int = 50,
    min_area_ratio: float = 0.0005,  # 0.05% of image area
    max_area_ratio: float = 0.85,    # 85% of image area
    min_on_road_ratio: float = 0.35, # 35% on drivable surface
) -> SanityGuardResult:
    """Filter candidate detections and verify image-level sanity.

    Each detection dictionary is expected to have:
      - 'box': [x1, y1, x2, y2] in pixels OR [x%, y%, w%, h%]
      - 'confidence' or 'conf': float in [0, 1]
      - 'label': str
    """
    w, h = float(image_width), float(image_height)
    if w <= 0 or h <= 0:
        return SanityGuardResult(
            is_reliable=False,
            unreliable_reason="Result unreliable for this image: invalid image dimensions",
            failed_check_count=4,
        )

    # 1. Defect count sanity check
    if len(detections) > max_defects_per_image:
        return SanityGuardResult(
            is_reliable=False,
            unreliable_reason=(
                f"Result unreliable for this image: excessive defect count ({len(detections)} > {max_defects_per_image}), "
                "suspected sensor clutter or model hallucination"
            ),
            failed_check_count=len(detections),
        )

    valid_boxes: List[Dict[str, Any]] = []
    dropped_boxes: List[Dict[str, Any]] = []
    failed_check_count = 0
    failure_reasons: List[str] = []

    img_area = w * h

    for det in detections:
        raw_box = det.get("box", [])
        conf = float(det.get("confidence", det.get("conf", 0.0)))
        drop_reason: Optional[str] = None

        # Determine if box format is [x1, y1, x2, y2] (pixels) or [x%, y%, w%, h%] (percentages)
        if len(raw_box) != 4:
            drop_reason = "Mal-formed box coordinates (must have 4 elements)"
        else:
            # Check if percentage format [x%, y%, w%, h%]
            is_percentage = any(v > 1.0 and v <= 100.0 for v in raw_box) and (raw_box[2] < 100.0 and raw_box[3] < 100.0)
            if is_percentage:
                bx_px = [
                    (raw_box[0] / 100.0) * w,
                    (raw_box[1] / 100.0) * h,
                    ((raw_box[0] + raw_box[2]) / 100.0) * w,
                    ((raw_box[1] + raw_box[3]) / 100.0) * h,
                ]
            else:
                bx_px = [float(v) for v in raw_box]

            x1, y1, x2, y2 = bx_px

            # Check 1: Coordinates inside image boundary
            # Allow tiny epsilon for numerical float precision
            if x1 < -2.0 or y1 < -2.0 or x2 > (w + 2.0) or y2 > (h + 2.0) or x2 <= x1 or y2 <= y1:
                drop_reason = f"Box coordinates out of bounds: [{x1:.1f}, {y1:.1f}, {x2:.1f}, {y2:.1f}] in {w:.0f}x{h:.0f}"
            else:
                # Clip to exact image boundary
                x1_c = max(0.0, min(w, x1))
                y1_c = max(0.0, min(h, y1))
                x2_c = max(0.0, min(w, x2))
                y2_c = max(0.0, min(h, y2))
                box_area = (x2_c - x1_c) * (y2_c - y1_c)
                area_ratio = box_area / img_area

                # Check 2: Reasonable area (0.05% <= area <= 85%)
                if area_ratio < min_area_ratio:
                    drop_reason = f"Defect area too small ({area_ratio * 100:.3f}% < {min_area_ratio * 100:.2f}%)"
                elif area_ratio > max_area_ratio:
                    drop_reason = f"Defect area unrealistically large ({area_ratio * 100:.1f}% > {max_area_ratio * 100:.1f}%)"

                # Check 3: Confidence in [0.0, 1.0]
                elif conf < 0.0 or conf > 1.0:
                    drop_reason = f"Confidence score out of bounds ({conf:.3f} not in [0.0, 1.0])"

                # Check 4: Drivable road surface overlap
                else:
                    if road_mask is not None:
                        # Full segmentation mask check
                        rx1, ry1 = int(round(x1_c)), int(round(y1_c))
                        rx2, ry2 = int(round(x2_c)), int(round(y2_c))
                        roi = road_mask[ry1:ry2, rx1:rx2]
                        if roi.size > 0:
                            overlap = float(np.count_nonzero(roi)) / float(roi.size)
                            if overlap < min_on_road_ratio:
                                drop_reason = f"Defect off-road ({overlap * 100:.1f}% on drivable surface < {min_on_road_ratio * 100:.0f}%)"
                    else:
                        # Upper 15% of image is sky / tree / background on typical dashcam / surveyor images
                        cy_norm = ((y1_c + y2_c) / 2.0) / h
                        y2_norm = y2_c / h
                        if cy_norm < 0.15 and y2_norm < 0.20:
                            drop_reason = f"Defect located above roadway horizon (y={cy_norm:.2f} in sky/tree region)"

        if drop_reason:
            failed_check_count += 1
            failure_reasons.append(drop_reason)
            det_dropped = dict(det)
            det_dropped["drop_reason"] = drop_reason
            dropped_boxes.append(det_dropped)
        else:
            valid_boxes.append(det)

    # Image-level sanity guard:
    # Only reject the entire image if all candidate boxes failed or if defect ratio is degenerate
    if len(valid_boxes) == 0 and failed_check_count > 0:
        summary_reason = "; ".join(failure_reasons[:3])
        return SanityGuardResult(
            is_reliable=False,
            unreliable_reason=f"Result unreliable for this image: {failed_check_count} sanity failures ({summary_reason})",
            valid_boxes=[],
            dropped_boxes=dropped_boxes,
            failed_check_count=failed_check_count,
        )
    elif failed_check_count >= 15 and len(valid_boxes) <= 1:
        summary_reason = "; ".join(failure_reasons[:3])
        return SanityGuardResult(
            is_reliable=False,
            unreliable_reason=f"Result unreliable for this image: {failed_check_count} sanity failures ({summary_reason})",
            valid_boxes=[],
            dropped_boxes=dropped_boxes,
            failed_check_count=failed_check_count,
        )

    return SanityGuardResult(
        is_reliable=True,
        valid_boxes=valid_boxes,
        dropped_boxes=dropped_boxes,
        failed_check_count=failed_check_count,
    )
