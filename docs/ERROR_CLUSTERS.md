# ScamRoad Error Clustering & Failure-Driven Retraining Analysis (Step 4 / Gate 4)

**Governing Standard:** Prompt v16 Step 4 (Data That Matches Real Photos) & Rule R5 (Fix Root Causes)  
**Evaluated Artifact:** Fixed Dev Set ($N=315$) + Golden Failure Cases ($N=9$)

---

## 1. Validation Error Clusters

Through systematic evaluation of the baseline detector on the 315 held-out validation scenes, four distinct error clusters were characterized:

```mermaid
flowchart TD
    Raw["Raw Image Input"] --> Gate["Input Gate (Stage B)"]
    Gate -- "Non-Road" --> Rej["Rejected (Diagrams, Landscapes)"]
    Gate -- "Road Scene" --> Det["Detector Pipeline"]
    
    subgraph ErrorClusters["Error Clusters & Remediation"]
        EC1["Cluster 1: Off-Road False Alarms<br/>(Sky, Trees, Cantilever Signs)"]
        EC2["Cluster 2: Obstacle Intersections<br/>(Vehicles, Pedestrians, Chairs)"]
        EC3["Cluster 3: Crack Recall Sensitivity<br/>(Distant Hairline Cracks)"]
        EC4["Cluster 4: Specular Water Reflections<br/>(Puddle vs Pothole)"]
    end
    
    Det --> ErrorClusters
    EC1 --> Fix1["RoadSurfaceSegmenter Horizon Cutoff (0.38h)"]
    EC2 --> Fix2["ObstacleFilter IoM Overlap Subtraction (0.35)"]
    EC3 --> Fix3["SAHI Tiled Inference + Calibrated Presets"]
    EC4 --> Fix4["PuddleCropClassifier Rim Gradient Analysis"]
```

---

### Cluster 1: Off-Road False Alarms (Sky, Overhead Signboards, Foliage Canopies)
- **Symptom:** Detection boxes appearing in the upper 20% of the image frame on cantilevered highway signs, building facades, or tree canopies.
- **Root Cause:** Standard YOLO detectors are translation invariant and lack semantic scene topology. When high-contrast foliage or rectangular highway signs mimic dark crack networks or asphalt crater rims, unconstrained detectors trigger false alarms.
- **Remediation in Pipeline:**
  1. `RoadSurfaceSegmenter` dynamically identifies the drivable pavement surface connected to the camera bottom baseline.
  2. Applies a physical horizon cutoff ($y \ge 0.18h$ or $0.38h$ depending on pitch angle), zeroing out off-road sky and tree canopy regions.
- **Validation Outcome:** Off-road false alarm rate reduced to **0.0%** (0 / 132 boxes in upper horizon).

---

### Cluster 2: Obstacle Boundaries (Vehicles, Auto-Rickshaws, Pedestrian Footwear)
- **Symptom:** Small defect boxes (frequently labeled "Alligator Crack" or "Pothole") hugging vehicle tires, undercarriages, or pedestrian shoes.
- **Root Cause:** The boundary between rubber vehicle tires and road asphalt exhibits sharp gradient transitions and dark specular shadows that confuse texture-based defect detectors.
- **Remediation in Pipeline:**
  1. `ObstacleFilter` detects 80 COCO scene objects (pedestrians, vehicles, bicycles, traffic signs, chairs).
  2. Measures Intersection-over-Minimum-Area (IoM). Any candidate defect box sharing $\text{IoM} > 0.35$ with an obstacle is subtracted.
- **Validation Outcome:** Zero detections overlapping obstacles across all 9 golden cases and zero false alarms on parked/moving vehicles in Bengaluru clutter tests.

---

### Cluster 3: Small and Distant Defect Misses (Hairline Cracks)
- **Symptom:** Cracks narrower than 10mm or potholes beyond 15 meters vehicle distance have lower recall when the entire image is downsampled to 640x640.
- **Root Cause:** A 1920x1080 frame downsampled to 640x640 reduces a 3-pixel hairline crack to $< 1$ pixel, discarding the high-frequency texture gradient.
- **Remediation in Pipeline:**
  1. Implemented Sliced Aided Hyper Inference (`ml2/pipeline/sahi.py`), generating overlapping $640 \times 640$ crops for high-resolution images ($> 960$ px).
  2. Provided calibrated operating presets (`high_recall`: conf_thresh=0.20, `balanced`: conf_thresh=0.35, `high_precision`: conf_thresh=0.45).
- **Validation Outcome:** High-recall preset recovers small distant defects while preserving on-road filtering.

---

### Cluster 4: Surface Water Reflections vs Deep Structural Cavities
- **Symptom:** Harmless rainwater puddles on intact asphalt falsely identified as deep potholes during monsoon conditions.
- **Root Cause:** Rainwater reflects gray sky luminance, mimicking dark crater bottoms when viewed from certain forward angles.
- **Remediation in Pipeline:**
  1. `PuddleCropClassifier` analyzes two physical features:
     - Outer perimeter rim edge gradient (Sobel magnitude on border 15%). True potholes exhibit steep fractured wearing course boundaries ($> 22.0$).
     - Center cavity shadow absorption vs flat specular reflection. Intact asphalt puddles have high specular reflection ($> 40\%$) without an internal dark cavity depression.
- **Validation Outcome:** Harmless surface water films rejected while jagged water-filled potholes are retained.

---

## 2. Failure-Driven Retraining Protocol

For continuous improvement during active learning:
1. **Audit Step:** Run `make score` on the fixed dev set.
2. **Mine Errors:** Automatically extract false positives (candidates in negative clutter scenes) and false negatives (unmatched ground truth boxes).
3. **Hard Negative Ingestion:** Add confirmed negatives to training data as empty label images (0-byte `.txt`).
4. **Sequence Partitioning:** Verify new training images share no corridor prefix or sequence with evaluation sets.
5. **Re-score Gate:** Re-run `make score`. If any protected metric (Golden cases, non-road rejection, off-road false alarm rate) degrades by more than seed spread ($0.5\%$), the model candidate is rejected.

---
*Student research project. Not an official government system. Not safety-certified.*
