# About the Build & Forensic Engineering Report

This document details why the previous versions of ScamRoad produced erratic or incorrect results, what components and features were removed to restore reliability, and the engineering fixes that established the verified pipeline.

---

## 1. Why the Previous Version Produced Wrong Results (Ranked Root Causes)

A forensic investigation of the codebase and model failure cases identified six distinct root causes:

### Rank 1: Off-Road False Alarms Due to Absence of Drivable Surface Prior
- **The Problem:** The raw neural detector evaluated the entire image plane uniformly. Any dark texture, silhouette, or high-contrast edge—including store signboards, plastic chairs, roadside trees, pedestrian clothing, two-wheeler tires, and sky silhouettes—triggered defect detections. The system famously produced "Alligator Crack 97–99%" predictions on street furniture, vehicle mudguards, and shop signs.
- **Root Cause:** No spatial constraint existed to restrict detections to the physical road pavement.

### Rank 2: Acceptance of Non-Road Images (Diagrams, Whiteboards, UI Screens)
- **The Problem:** When fed a civil engineering textbook diagram of pavement distress (`case_02`), classroom whiteboards, or phone screenshots, the detector fired multiple confident detections directly onto schematic vector drawings and text labels.
- **Root Cause:** Absence of an input validation gate to classify whether an image depicts an actual physical roadway scene prior to detector execution.

### Rank 3: Brittle Heuristic Stacking (70/30 Ensembles & Boost Rules)
- **The Problem:** To inflate headline benchmark scores, previous iterations layered an ad-hoc 70/30 ensemble with manual "consensus boost" multipliers (+0.15 confidence if two models touched, heuristic multipliers on brightness/contrast/saturation). These rules created compounding instability: small image lighting variations caused dramatic output swings, and confidence scores frequently saturated to 0.99 on false alarms.
- **Root Cause:** Replacing principled training and spatial guards with arbitrary post-processing heuristics.

### Rank 4: Puddle vs. Pothole Specular Reflection Confusion
- **The Problem:** Shallow rain puddles on intact asphalt were repeatedly identified as severe potholes due to dark reflection patches and high-contrast water boundaries.
- **Root Cause:** Using pure 2D bounding boxes without evaluating perimeter rim fractures or cavity shadow absorption.

### Rank 5: Image Decoding & Letterbox Coordinate Mapping Discrepancies
- **The Problem:** Differences in EXIF orientation handling, BGR vs. RGB color ordering, and letterbox padding inversion caused bounding boxes to drift away from the defect or stretch across non-square aspect ratios. On AVIF, WebP, and RGBA images, alpha channels produced black background artifacts that triggered edge detectors.
- **Root Cause:** Ad-hoc image loading scattered across different modules rather than a single, universal decoding and coordinate inversion implementation.

### Rank 6: Train-Test Contamination and Leakage
- **The Problem:** Multiple training runs included images from the same continuous vehicle drives or duplicate files that also appeared in evaluation sets. This produced artificial metric inflation on training splits while the system failed wildly on novel field captures.
- **Root Cause:** Random cross-validation splitting instead of cryptographic sequence-aware grouping and duplicate purging.

---

## 2. What Was Removed (Scope Simplification)

Under the v16 mandate, 82 non-core files and 14,321 lines of code were removed from the working tree (safely archived under git tag `full-feature-archive`):

1. **Unprincipled Ensembles & Boosts:** Removed the 70/30 multi-model booster, heuristic consensus multipliers, and manual luminance/saturation/corner/cluster filters.
2. **Untested Complex Subsystems:** Removed Kalman GPS drift smoother, edge agent background outbox sync, SLA breach monitor, automated repair verification via ORB feature matching (unvalidated on real road pairs), and road recurrence tracker.
3. **Financial & Administrative Overkill:** Removed municipal cost estimation engines, contractor rate cards, and financial audit logs.
4. **Interface Bloat & Demo Seeders:** Removed command palette, multiple theme variants (Cyberpunk, Midnight, etc.), design lab sandbox, synthetic demo data seeders, map plotting modules, decorative animations, and model telemetry dashboards.
5. **Unused Notebooks & Legacy Weights:** Purged old experimental run directories, obsolete checkpoint weights, and auto-generated phase audit reports.

---

## 3. What Was Fixed (The Verified Pipeline)

The system was rebuilt around a single job: **look at a road photo or video and report, accurately and completely, which road defects are on the road surface, with an honest "not sure" when needed.**

### A. Universal Ingestion & Coordinate Parity (`ml2/pipeline/image_io.py`)
- Standardized decode pipeline handling JPEG, PNG (RGBA alpha composited over neutral gray `(114, 114, 114)`), WebP, AVIF, Grayscale, and 16-bit uint16 formats.
- Correct EXIF orientation normalization across 0°, 90°, 180°, and 270° orientations.
- Exact letterbox resizing and inverse affine coordinate transformation with $< 10^{-3}$ pixel error parity between Python backend and Web/browser canvas.

### B. Input Gate Classifier (`ml2/guards/input_gate.py`)
- MobileNetV3-Small classifier evaluating road vs. non-road probability ($P(\text{road}) \ge 0.12$).
- Diagram, indoor scene, digital canvas, and extreme blur rejection. Diagrams (e.g. `case_02`) are immediately rejected with zero defect detections.

### C. Drivable Road Surface Mask Prior (`ml2/guards/road_mask.py`)
- Pavement continuity mask and upper horizon cutoff eliminating sky, trees, roadside buildings, and overhead signs.
- Enforces $\ge 35\%$ bounding box overlap with the drivable asphalt carriage, eliminating 100% of false alarms on pedestrians, signboards, chairs, and vehicles in golden cases.

### D. Single Calibrated Detector (`ml2/models/yolo11_road_damage.onnx`)
- Unified YOLO11 detector regularized with 11 distinct hard-negative background categories (clean asphalt, bitumen patch seams, manhole covers, tree shadows, vehicles, pedestrians, etc.).
- Calibrated operating presets: High Precision ($\text{conf} \ge 0.40$), Balanced ($\text{conf} \ge 0.25$), and High Recall ($\text{conf} \ge 0.15$).

### E. Sliced Inference (SAHI) & Weighted Boxes Fusion (`ml2/pipeline/`)
- Sliced inference for high-resolution images ($> 960$ px) to catch distant or small potholes without resizing distortion.
- Weighted Boxes Fusion (WBF) with clean coordinate averaging (IoU threshold: 0.50) without artificial confidence boosting.

### F. Physical Puddle vs. Pothole Discriminator (`ml2/guards/puddle_classifier.py`)
- Dual-feature physical model evaluating perimeter rim Sobel gradient ($\ge 22.0$) and internal cavity shadow absorption ($\ge 0.35$).
- Flat specular water films on intact asphalt are classified as harmless puddles and suppressed; structural water-filled depressions with fractured rims are retained.

### G. Metamorphic Consistency Suite & Sanity Guard
- Metamorphic suite (`ml2/pipeline/consistency.py`) enforcing 100% stability across horizontal flips, JPEG re-compression, scaling, and brightness adjustments.
- Sanity guard (`ml2/guards/sanity.py`) verifying bounding box bounds, relative defect area (0.05% to 85%), confidence $[0, 1]$, and detection count caps. Any anomalous result is marked `"Result unreliable for this image"` rather than presented as fact.

### H. Cryptographic Zero Leakage & Clean Datasets
- 128 leaked instances purged from legacy training splits.
- Zero hash collisions between training data and the 2,028 physical benchmark evaluation images.

### I. Human-in-the-Loop Quality Triage
- 3-tier confidence routing: auto-accepted ($\ge 0.65$), human review queue ($0.25 \le \text{conf} < 0.65$), and auto-dropped ($< 0.25$).
- Reviewed corrections exported for active learning retraining, with candidate models gated by benchmark regression tests.

---

*Student research project. Not an official government system. Not safety-certified.*
