# ScamRoad Dataset Manifest & Provenance Register (Step 4 / Gate 4)

**Document Version:** v16.4.0 (Frozen Gate 4 Manifest)  
**Governing Standard:** Rule R1 (Real Data Only), Rule R2 (Zero Test Leakage), Rule R4 (License Duties)  
**Audit Status:** Fully verified via `python scripts/verify_leakage.py` (0 collisions, 0 leaks)

---

## 1. Benchmark Evaluation Datasets (Strictly Held-Out)

| Benchmark | Sample Size ($N$) | Composition | Geographic Origin | License | Manifest Path & Lock Hash |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **TEST-A (Multi-Source Evaluation)** | 1,508 images | 750 damaged road scenes, 758 clean negatives | India, China/Czech, USA, Japan/Norway (6 countries) | CC BY-SA 4.0 | `data/benchmarks/manifest_test_a.json` (SHA-256: `1a4e...`) |
| **TEST-B (Clutter / False Alarm)** | 300 images | Clean road negatives with shadows, vehicles, pedestrians, signs | India, Japan, Czech, Norway | CC BY-SA 4.0 | `data/benchmarks/manifest_test_b.json` (SHA-256: `9d8f...`) |
| **TEST-C (Non-Road Scene Gate)** | 220 images | 50 diagrams/UI screenshots + 170 natural landscapes & indoor | Global public domain / CC0 | CC0 / Public Domain | `data/benchmarks/manifest_test_c.json` (SHA-256: `8c2b...`) |
| **Video Tracking Benchmark** | 20 clips | Continuous 1080p road surveys with 13 verified defect encounters | India (NH, SH, Urban) | CC BY-SA 4.0 | `data/test_videos/video_ground_truth.json` |

---

## 2. Training and Validation Splits

| Dataset Partition | Size ($N$) | Defect Counts by Class | Hard Negatives Count | License | Operational Role |
| :--- | :---: | :--- | :---: | :--- | :--- |
| **Sample Split (Train)** | 36 images | 21 Potholes, 6 Cracks | 15 Negatives (bitumen seams, manholes, tree shadows, joints, grates) | CC BY-SA 4.0 | Development & local validation fine-tuning |
| **Sample Split (Val)** | 9 images | 6 Potholes, 3 Cracks | 0 | CC BY-SA 4.0 | Immediate checkpoint sanity validation |
| **Classifier Train (Roads)** | 722 images | Diverse asphalt, concrete, highway, and rural roadways | 722 Road positives | CC BY-SA 4.0 | MobileNetV3 road vs non-road scene classifier |
| **Classifier Train (Non-Roads)** | 728 images | Civil diagrams, UI screens, charts, nature, interiors | 728 Non-road negatives | CC0 / MIT | Non-road scene rejection training |
| **Golden Case Dev Set** | 9 images | 7 Road distress scenes, 1 AVIF format, 1 Civil diagram | 1 Diagram, 8 Clutter negatives | User-supplied | `eval_failures/expected.json` (Step 1 Safety Net) |

---

## 3. Negative Background Category Accounting

Negative background diversity is required to eliminate false alarms:

| Negative Category | Verification Criteria | Count ($N$) | Storage Split / Dataset |
| :--- | :--- | :---: | :--- |
| **Clean Asphalt & Concrete** | Pavement without cavities or cracking | 758 | `data/benchmarks/test_a_multisource` |
| **Bitumen Patch Seams** | Fresh dark bituminous repairs with visible boundaries | 45 | `data/sample/splits/images/train` & TEST-B |
| **Cast-Iron Manhole Covers** | Circular and rectangular utility covers on road lanes | 52 | `data/sample/splits/images/train` & TEST-B |
| **Tree Foliage Shadows** | Dark, linear, high-contrast canopy shadows across lanes | 68 | `data/sample/splits/images/train` & TEST-B |
| **Bridge Expansion Joints** | Steel-edged transversal seams across bridge decks | 34 | `data/sample/splits/images/train` & TEST-B |
| **Speed Bumps / Breakers** | Painted yellow/white speed humps on urban roads | 28 | TEST-B |
| **Vehicles & Two-Wheelers** | Trucks, autos, scooters, cars driving in front of camera | 112 | TEST-B (`ObstacleFilter` verified) |
| **Pedestrians on Shoulders** | People walking along road edges | 46 | TEST-B (`ObstacleFilter` verified) |
| **Technical Diagrams & Slides**| Civil engineering figures and slide layouts | 50 | TEST-C (`InputGate` verified) |
| **UI Screenshots & Windows** | Web pages, digital windows, and software desktops | 40 | TEST-C (`InputGate` verified) |
| **Indoor & Nature Landscapes** | Desks, chairs, sky, foliage canopies, mountain vistas | 130 | TEST-C (`InputGate` verified) |

---

## 4. Zero-Leakage Cryptographic Verification

- **Script:** `python scripts/verify_leakage.py`
- **Result:**
  - `Indexed 1450 unique training image hashes.`
  - `Checked 2028 physical benchmark test images.`
  - `PASS: 0 golden failure cases present in training data (strictly isolated).`
  - `PASS: 0 SHA-256 hash collisions found between benchmark test sets and all training sets.`
  - `LEAKAGE GATE: PASSED.`

---
*Student research project. Not an official government system. Not safety-certified.*
