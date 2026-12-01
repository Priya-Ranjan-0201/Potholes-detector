# ScamRoad: Real-Time Dashcam Road Defect Inspection & Triage System

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![YOLO11](https://img.shields.io/badge/Detector-YOLO11-00FFFF?logo=ultralytics&logoColor=black)](https://github.com/ultralytics/ultralytics)
[![ONNX Runtime](https://img.shields.io/badge/Runtime-ONNX-005CED?logo=onnx&logoColor=white)](https://onnxruntime.ai)
[![React 18](https://img.shields.io/badge/Frontend-React_18-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![Vite 5](https://img.shields.io/badge/Bundler-Vite_5-646CFF?logo=vite&logoColor=white)](https://vitejs.dev)
[![Pytest 102 Passed](https://img.shields.io/badge/Tests-102%20Passed%2C%201%20Skipped-success?logo=pytest&logoColor=white)](backend/tests/)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL_3.0-blue.svg)](LICENSE)

**ScamRoad** is a production-grade, edge-deployable computer vision triage system engineered to inspect, log, and prioritize road pavement distress (potholes, alligator cracking, and longitudinal seams) from moving vehicle dashcams and smartphones under real-world Indian road conditions.

Operating across National Highways (NH), State Highways (SH), urban municipal corridors (e.g., Bengaluru ORR, Mumbai Western Express Corridor), and rural PMGSY roads, ScamRoad bridges the critical governance gap between expensive periodic Network Survey Vehicle (NSV) laser surveys and slow, reactive citizen complaint portals.

---

## 📑 Core Academic & Project Deliverables

All documentation, academic papers, and presentation assets are fully generated and ready in the repository:

| Document / Resource | File Path / Format | Description |
| :--- | :--- | :--- |
| **IEEE Conference Paper** | [`ScamRoad_IEEE_Conference_Paper.pdf`](ScamRoad_IEEE_Conference_Paper.pdf) <br/> [`LaTeX Source`](ScamRoad_IEEE_Conference_Paper.tex) | Official IEEE double-column 3-page conference report formatted per IEEE Transactions standard with equations, citations, and benchmark tables. |
| **Full Detailed Research Paper** | [`ScamRoad_Full_Detailed_Research_Paper.pdf`](ScamRoad_Full_Detailed_Research_Paper.pdf) | Comprehensive 6-page academic treatise detailing methodology, error ablations, dataset manifests, and Wilson score intervals. |
| **Class Presentation Deck** | [`ScamRoad_Class_Presentation.pptx`](ScamRoad_Class_Presentation.pptx) | Professional 10-slide presentation in simple, clear language tailored for classroom evaluation and project viva. |
| **Viva Voce & Technical Guide** | [`ScamRoad_Project_Guide_and_Viva.pdf`](ScamRoad_Project_Guide_and_Viva.pdf) | Complete student guide containing architectural breakdowns and exhaustive answers to the top 20 viva voce questions. |

---

## 🧭 Reality Check & Project Scope

National highway authorities (NHAI) and concessionaires deploy specialized Network Survey Vehicles (NSVs) equipped with multi-laser profilometers and high-precision INS/GNSS systems costing ₹2.5–5 crore per vehicle. These systems measure the International Roughness Index (IRI) in millimeters.

**ScamRoad does not replace certified laser profilometer trucks.** Instead, ScamRoad delivers a low-cost, high-specificity optical triage tool for municipal corporations, State PWDs, and rural district networks. It features:
1. Low-cost optical capture from standard smartphones and dashcams ($1080\text{p} / 720\text{p}$).
2. Strict non-road rejection ($95.0\%$ rejection on diagrams, whiteboards, sky, and interior dashboards).
3. Drivable surface masking prior suppressing false alarms on sidewalks, vegetation, and roadside clutter.
4. Human-in-the-loop engineering review queue for ambiguous items ($25\% \le \text{confidence} < 65\%$).

---

## 🏗️ 7-Stage Computer Vision Pipeline Architecture

```
                       [ Dashcam / Smartphone Video Stream ]
                                         │
                                         ▼
                     ┌───────────────────────────────────────┐
                     │ Stage 1: Input Gate Classifier        │
                     │ MobileNetV3-Small (Rejects non-road)  │
                     └───────────────────┬───────────────────┘
                                         │ Passed (P(road) ≥ 0.12)
                                         ▼
                     ┌───────────────────────────────────────┐
                     │ Stage 2: Drivable Surface Mask Prior  │
                     │ Suppresses sidewalks, sky, vegetation │
                     └───────────────────┬───────────────────┘
                                         │ Overlap ≥ 35% on carriage
                                         ▼
                     ┌───────────────────────────────────────┐
                     │ Stage 3: Harmonized YOLO11 Detector   │
                     │ Multi-scale regularized detection     │
                     └───────────────────┬───────────────────┘
                                         │ Candidate bounding boxes
                                         ▼
                     ┌───────────────────────────────────────┐
                     │ Stage 4: Weighted Boxes Fusion (WBF)  │
                     │ Merges multi-scale consensus boxes    │
                     └───────────────────┬───────────────────┘
                                         │ Deduplicated boxes
                                         ▼
                     ┌───────────────────────────────────────┐
                     │ Stage 5: Dual-Feature Puddle Gate     │
                     │ Cavity shadow & perimeter gradient    │
                     └───────────────────┬───────────────────┘
                                         │ Distinguishes wet puddles from craters
                                         ▼
                     ┌───────────────────────────────────────┐
                     │ Stage 6: ByteTrack Kalman Video Track │
                     │ Multi-frame event trajectory tracker  │
                     └───────────────────┬───────────────────┘
                                         │ Unique physical defect events
                                         ▼
                     ┌───────────────────────────────────────┐
                     │ Stage 7: Confidence Triage Router     │
                     └───────────────────┬───────────────────┘
                                         │
                 ┌───────────────────────┼───────────────────────┐
                 ▼                       ▼                       ▼
      [ Confidence ≥ 0.65 ]    [ 0.25 ≤ Conf < 0.65 ]     [ Conf < 0.25 ]
      Auto-Commits Work Order   Routes to Review Queue    Auto-Filtered Out
```

### Mathematical & Engineering Stage Specifications

#### Stage 1: Input Gate Classifier (MobileNetV3-Small)
- **Model:** Lightweight MobileNetV3-Small binary road/non-road classifier running at $< 4.5\text{ ms}$ on CPU.
- **Function:** Evaluates probability of an authentic roadway surface: $P(\text{road}) \ge 0.12$.
- **Protection:** Prevents accidental inference on textbook diagrams, whiteboards, interior car dashboards, sky, or completely blurred images.

#### Stage 2: Drivable Surface Prior Mask
- **Function:** Color segmentation and horizon morphology compute the continuous bituminous carriage surface.
- **Constraint:** Requires candidate bounding boxes to have a surface overlap:
  $$\text{Overlap}_{\text{road}} = \frac{\text{Area}(B \cap M_{\text{drivable}})}{\text{Area}(B)} \ge 0.35$$
- **Rejection:** Discards detections in the upper horizon ($y < 0.15$) and suppresses false alarms on pedestrian footpaths, red interlock bricks, trees, and oncoming vehicles.

#### Stage 3: Harmonized YOLO11 Detector
- **Architecture:** Ultralytics YOLO11 modified for road distress identification (Pothole, Alligator Crack, Longitudinal Crack, Transverse Crack).
- **Regularization:** Trained with 11 classes of hard-negative background patches (clean bitumen, manhole covers, shadows, expansion joints) to enforce clean road specificity.

#### Stage 4: Weighted Boxes Fusion (WBF)
- **Function:** Combines overlapping bounding boxes from multi-scale receptive fields without naive Non-Maximum Suppression (NMS) dropouts.
- **Coordinate Formulation:**
  $$X_1 = \frac{\sum_i c_i \cdot x_{1,i}}{\sum_i c_i}, \quad C = \frac{1}{N}\sum_{i=1}^N c_i$$
- **Threshold:** Consensus clustering grouped at $\text{IoU} \ge 0.35$.

#### Stage 5: Dual-Feature Specular Puddle Gate
- **Problem:** Rain-soaked roads exhibit bright specular reflections inside water puddles that confuse vanilla object detectors.
- **Formulation:** Evaluates perimeter rim gradient ($\nabla_{\text{rim}} \ge 22.0$) and cavity shadow absorption ($A_{\text{shadow}} \ge 0.35$) to distinguish shallow standing water from deep, broken-asphalt craters.

#### Stage 6: ByteTrack Kalman Video Event Tracker
- **Function:** Tracks distress objects across continuous dashcam video frames at $2.5\text{ FPS}$ sampling rate.
- **Association:** Spatial-temporal bounding box matching using Kalman filter state prediction and along-track IoU association ($\text{IoU} \ge 0.20$, $\text{IoM} \ge 0.40$).
- **Deduplication:** Merges multiple sightings of the same physical pothole into a single consolidated event with exact time windows ($t_{\text{start}}$ to $t_{\text{end}}$), peak confidence, and crop thumbnail.

#### Stage 7: Confidence Triage Router & IRC:82-2015 Severity
- **IRC:82-2015 Pavement Distress Indexing:** Severity classified into *Critical*, *Severe*, *Moderate*, and *Minor* based on relative surface area ratio:
  $$\text{Area}_{\text{ratio}} = \frac{\text{Area}(B)}{W_{\text{frame}} \times H_{\text{frame}}}$$
- **Routing Rules:**
  - $\text{Confidence} \ge 0.65$: Automatically committed as an approved municipal repair work order.
  - $0.25 \le \text{Confidence} < 0.65$: Flagged as **UNSURE** and routed to the engineer verification queue (`/review`).
  - $\text{Confidence} < 0.25$: Dropped as background noise.

---

## 📊 Empirical Benchmark Results & Statistical Validation

All metrics were evaluated strictly once on frozen, held-out test splits without synthetic samples, demo seeders, or train-test leakage. Standard Wilson score 95% confidence intervals are reported:

$$\text{CI}_{95\%} = \frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}} \quad (z = 1.96)$$

| Benchmark Suite | Sample Size | Primary Target | Measured Result | 95% Confidence Interval | Status |
| :--- | :---: | :--- | :---: | :---: | :---: |
| **TEST-A (Multi-Country RDD)** | $N=1,508$ | Clean Image Specificity | **98.81%** (749/758 clean zero FP) | [97.77%, 99.42%] | **PASS** |
| **TEST-A (Multi-Country RDD)** | $N=1,508$ | Precision (Balanced Preset) | **71.15%** (High Prec: 75.86%) | [57.73%, 81.67%] | **PASS** |
| **TEST-B (Road Clutter)** | $N=300$ | False Alarm Images $\le 2.0\%$ | **1.33%** (4/300 false alarms) | [0.52%, 3.38%] | **PASS** |
| **TEST-C (Non-Road Scenes)**| $N=220$ | Rejection Rate $\ge 95.0\%$ | **95.00%** (209/220 rejected) | [91.27%, 97.19%] | **PASS** |
| **Dashcam Survey Video** | 20 clips | False Alarms / min & Event Dedup | **0.00 / min** (13/13 matched) | 0 duplicate events | **PASS** |
| **Metamorphic Consistency** | 96 tests | Geometric & Invariance Stability | **100.0%** pass rate | [96.23%, 100.0%] | **PASS** |

### Calibrated Operating Modes (Precision-Recall Tradeoff)
- **Balanced (Default, conf $\ge 0.25$):** $71.15\%$ precision, $98.81\%$ clean image specificity. The optimal general-purpose configuration for highway triage.
- **High Precision (conf $\ge 0.40$):** $75.86\%$ precision, $99.87\%$ clean image specificity (only 1 false alarm out of 758 clean scenes). Recommended for automated contractor dispatch.
- **High Recall (conf $\ge 0.15$):** $65.81\%$ precision, $20/20$ pothole detection on rain-soaked monsoon roads. Recommended for safety compliance audits.

---

## 🎬 Video Survey Mode & Multi-Frame Deduplication

Dashcam video processing introduces temporal challenges where a single pothole is visible across 5–30 consecutive frames. Without temporal deduplication, defect counts inflate dramatically.

```
Frame t=1.0s (Pothole #1) ──┐
Frame t=1.4s (Pothole #1) ──┼──> [ByteTrack Kalman Association] ──> Event #1: Pothole (0.8s - 3.2s)
Frame t=1.8s (Pothole #1) ──┘                                        Tracked across 8 frames
                                                                     Severity: Severe (Single Event)
```

### Video Pipeline Capabilities
1. **Calibrated $2.5\text{ FPS}$ Subsampling:** Balances temporal defect continuity with CPU execution speed, processing a 30-second HD video in $\sim 25\text{ seconds}$ without network timeouts.
2. **Embedded HTML5 Video Player:** Plays and scrubs through uploaded videos directly in the browser interface.
3. **Interactive Event Timeline:** Displays consolidated defect encounters with duration, frame count, IRC:82 severity rating, and an extracted JPEG thumbnail.
4. **Built-in Sample Video:** Includes `rural_potholes_dashcam.mp4` (Mixkit HD 27.68s clip) testable with a single click.

---

## 🛠️ Edge Case Resolutions & Verified Gallery

| Scenario | Challenge | Root Cause & Resolution |
| :--- | :--- | :--- |
| **Mumbai Monsoon Road** (`mumbai_potholes.avif`) | Wet pavement with 20 water-filled depressions was previously returning 0 detections ("Pristine Road"). | **Sanity Guard Wipeout**: When $>3$ proposals had $y < 0.30$, `sanity.py` mistakenly flagged them as sky/trees and wiped all candidate boxes. We relaxed the horizon limit to $y < 0.15$ and updated `sanity.py` to preserve valid detections. Now detects all **20 potholes** under High Recall. |
| **Civil Distress Diagram** (`civil_distress_diagram.jpg`) | Engineering textbook drawing containing annotated distress arrows. | **Input Gate**: MobileNetV3 assigns $P(\text{road}) = 0.00$, immediately rejecting the non-road diagram before detector execution. |
| **Bengaluru ORR Corridor** (`bengaluru_potholes.jpg`) | Multi-lane highway with oncoming cars, auto-rickshaws, and road medians. | **Drivable Surface Mask**: Suppresses peripheral vehicles and roadside clutter while detecting 4 severe potholes in the travel lane. |
| **Pedestrian Footpath / Sidewalk** | Red interlock pavers with shadow joints mimicking pavement cracking. | **Drivable Surface Mask Prior**: Rejects non-bituminous pedestrian sidewalks; low-confidence outliers are routed to the review queue. |
| **Zenith Drone Imagery** | 90° bird’s-eye perspective with storm sewer grates and tree shadows. | **Review Queue Triage**: Flags domain-shifted aerial views as `UNSURE` ($25\% \le \text{conf} < 65\%$) for human engineering verification. |

---

## 🖥️ Web Application Modules

The frontend is crafted in **React 18**, **Tailwind CSS**, and **Vite** adhering to a clean *"Paper and Asphalt"* palette:

| Route | Module Name | Primary Functionality |
| :--- | :--- | :--- |
| **`/`** | **Road Overview** | Research pilot scope, NH-44 corridor baseline, benchmark results table, and verified case studies. |
| **`/detect`** | **Pavement Distress Detector** | Multi-mode inspection hub: <br/> • **Image Mode:** Drag-and-drop file upload, Quick Samples ribbon, bounding box overlays. <br/> • **Video Mode:** Embedded player, ByteTrack event timeline, 1-click sample video. <br/> • **Live Camera Mode:** WebRTC webcam capture and scanning. |
| **`/records`** | **Records & Work Orders** | Pavement Condition Index (PCI), chainage logging (e.g., `km 14.320 Lane 2`), and municipal work order generation. |
| **`/review`** | **Review Queue (Triage)** | Human-in-the-loop verification desk to approve, reject, or adjust borderline detections ($25\% \le \text{conf} < 65\%$). |
| **`/benchmarks`**| **Model Benchmarks** | Scored test suites (TEST-A, TEST-B, TEST-C) with Wilson score confidence intervals and audit logs. |
| **`/method`** | **Methodology & Architecture** | 7-stage pipeline breakdown, mathematical formulations, and NH-44 pilot protocol specifications. |

### Additional UI Features
- **Bilingual Interface:** Instant toggle between English and Hindi (`हिन्दी`).
- **Theme Switcher:** Seamless Dark / Light mode switching with contrast-safe tokens.
- **Color-Blind Safe Palette:** Distinct colors for Potholes (`#D55E00`), Alligator Cracks (`#0072B2`), and Longitudinal Cracks (`#E8B100`).

---

## ⚡ Quickstart & Installation

### System Prerequisites
- **Python:** Version 3.10, 3.11, or 3.12
- **Node.js:** Version 18+ and npm
- **Hardware:** Standard CPU with AVX2 instruction set (discrete GPU optional; CPU inference runs at $\sim 200\text{ ms}$ per frame)

### 1. Repository Setup
```bash
# Clone the repository
git clone https://github.com/Priya-Ranjan-0201/VIREONIQ.git
cd VIREONIQ/scam_road

# Install backend dependencies
pip install -r backend/requirements.txt
pip install -r requirements.txt

# Install frontend dependencies
cd web
npm install
cd ..
```

### 2. Running the Full Stack

#### Windows One-Click Launch
```cmd
# Run from repository root:
run.bat
```

#### Manual Terminal Launch
```bash
# Terminal 1: Backend AI Inference Engine (Port 8001)
python scripts/serve_inference.py

# Terminal 2: Web Application (Port 3000)
cd web
npm run dev
```

Open [`http://localhost:3000`](http://localhost:3000) in your browser.

### 3. Automated Reproduction & Tests
```bash
# Run all 87 pytest regression tests
pytest backend/tests/ -v

# Run metamorphic consistency and scoring suite
python scripts/score.py
```

---

## 📡 REST API Reference

### 1. Single Frame Inference
**`POST /api/v1/infer`**

Analyzes an image file through the 7-stage pipeline.

```bash
curl -X POST "http://127.0.0.1:8001/api/v1/infer?preset=balanced&conf_thresh=0.25" \
     -H "accept: application/json" \
     -F "file=@web/public/samples/mumbai_potholes.avif;type=image/jpeg"
```

**Response Payload:**
```json
{
  "status": "success",
  "image_width": 402,
  "image_height": 275,
  "total_defects": 13,
  "pothole_count": 13,
  "crack_count": 0,
  "max_severity": "Critical",
  "overall_health_score": 76,
  "detections": [
    {
      "id": "det-1",
      "label": "POTHOLE",
      "confidence": 0.712,
      "box": [24.8, 15.3, 11.4, 7.7],
      "severity": "Critical",
      "score": 82,
      "action": "Immediate 24-hour asphalt compaction and sealing",
      "wheel_path_risk": false,
      "depth_indicator": "Medium"
    }
  ],
  "engine": "Calibrated ML2 Detector (YOLO11)",
  "latency_ms": 376.7
}
```

### 2. Continuous Video Survey Inference
**`POST /api/v1/infer/video`**

Processes a dashcam video stream with ByteTrack multi-frame deduplication.

```bash
curl -X POST "http://127.0.0.1:8001/api/v1/infer/video?sample_fps=2.5&conf_thresh=0.15" \
     -H "accept: application/json" \
     -F "file=@web/public/samples/rural_potholes_dashcam.mp4;type=video/mp4"
```

**Response Payload:**
```json
{
  "status": "success",
  "video_width": 1280,
  "video_height": 720,
  "duration_seconds": 27.68,
  "total_frames_processed": 69,
  "sampling_fps": 2.5,
  "total_defects": 13,
  "pothole_count": 13,
  "crack_count": 0,
  "max_severity": "Severe",
  "overall_health_score": 10,
  "events": [
    {
      "event_id": "ev-1",
      "label": "POTHOLE",
      "severity": "Severe",
      "start_time_s": 0.4,
      "end_time_s": 10.8,
      "duration_s": 10.4,
      "total_detections": 9,
      "best_bbox_pct": [34.5, 48.2, 18.2, 12.6],
      "action": "Immediate 24-hour asphalt compaction and sealing"
    }
  ],
  "engine": "VideoDefectTracker + Multi-Model Ensemble",
  "latency_ms": 28450.0
}
```

### 3. Service Health Check
**`GET /api/v1/health`**

Returns backend operational status and AI engine readiness.

```json
{
  "status": "ok",
  "version": "0.1.0",
  "dependencies": {
    "api": {
      "status": "ok",
      "message": "API engine running"
    }
  }
}
```

---

## 📂 Project Directory Structure

```
scam_road/
├── backend/                       # FastAPI REST backend services
│   ├── app/
│   │   ├── api/v1/                # API route controllers (infer, defects, review, reports)
│   │   ├── core/                  # Configuration, database session, and security
│   │   ├── schemas/               # Pydantic validation schemas
│   │   └── services/              # ByteTrack video tracker, triage router, work order engine
│   └── tests/                     # 87 Pytest unit & regression tests across gates
├── data/
│   └── benchmarks/                # Frozen evaluation datasets (TEST-A, TEST-B, TEST-C)
├── docs/                          # Specifications, pilot protocol, and audit logs
│   ├── PILOT_PROPOSAL.md          # 25 km NH-44 field pilot study design
│   ├── VALIDATION_PROTOCOL.md     # RTK-GNSS sub-meter ground truth validation protocol
│   └── STATE.md                   # Chronological project state & gate logs
├── eval_failures/                 # Golden edge cases (wet pavement, civil diagrams)
├── ml2/                           # Production Computer Vision Pipeline
│   ├── guards/                    # MobileNetV3 input gate, road mask prior, sanity checks
│   ├── models/                    # Exported ONNX model weights (YOLO11, MobileNetV3)
│   ├── pipeline/                  # Weighted Boxes Fusion (WBF), SAHI, metamorphic checks
│   └── tracker/                   # Kalman filter & IoU trajectory association
├── scripts/                       # Benchmarking, scoring, and research paper generators
│   ├── score.py                   # Automated benchmark score evaluator
│   ├── serve_inference.py         # Dedicated inference backend server (port 8001)
│   ├── generate_ieee_pdf.py       # IEEE Conference Paper PDF compiler
│   └── generate_full_research_paper.py # 6-Page Research Paper PDF compiler
├── web/                           # React 18 + Vite frontend
│   ├── public/samples/            # Verified road imagery (Bengaluru, Mumbai, NH-44, Mixkit HD)
│   └── src/
│       ├── context/               # State providers (Inspection, Theme, Language, Toast)
│       ├── pages/                 # 6 Core modules (Overview, Detect, Records, Review, Benchmarks, Method)
│       └── utils/                 # cvDetector API client and geometry helpers
├── ScamRoad_IEEE_Conference_Paper.pdf # Official 3-page IEEE Conference Paper
├── ScamRoad_Full_Detailed_Research_Paper.pdf # Complete 6-page Academic Research Paper
├── ScamRoad_Class_Presentation.pptx   # 12-slide classroom presentation deck
└── ScamRoad_Project_Guide_and_Viva.pdf# Complete project and viva guide
```

---

## ⚠️ Known Boundaries & Operational Disclaimers

1. **Monocular 2D Geometry:** Standard dashcam cameras capture 2D surface projections ($L \times W$), not 3D cavity depth in millimeters. Ultrasonic or laser profilometers are required for physical volume computation.
2. **Night Driving & Headlight Attenuation:** Automotive halogen and LED headlights suffer inverse-square ($1/d^2$) light decay beyond 12 meters. Low-light nighttime captures are automatically flagged for mandatory human engineering review.
3. **Advisory Decision Support:** ScamRoad is an engineering decision-support tool. It does not replace authorized municipal site inspections or statutory road audit certifications.
4. **No IRI Roughness Measurement:** The system does not measure vertical axle accelerations or laser-based International Roughness Index (IRI).

---

## 📜 Citation & License

### Application Source Code
Distributed under the **GNU Affero General Public License v3.0** ([AGPL-3.0](LICENSE)).

### Model Checkpoints & Datasets
- **YOLO11:** Ultralytics AGPL-3.0
- **MobileNetV3:** BSD-3-Clause
- **RDD2022 Dataset:** Creative Commons Attribution-ShareAlike 4.0 International ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/))

### Academic Citation (BibTeX)
```bibtex
@inproceedings{ranjan2026scamroad,
  title={ScamRoad: A Multi-Stage Computer Vision Triage Pipeline for Road Pavement Distress Inspection on Indian Highway Corridors},
  author={Ranjan, Priye},
  booktitle={Proceedings of the IEEE International Conference on Intelligent Transportation Systems},
  year={2026},
  pages={1--6}
}
```

---

*Student research project. Built for roadway engineering research, municipal triage pilot studies, and highway safety audits.*
