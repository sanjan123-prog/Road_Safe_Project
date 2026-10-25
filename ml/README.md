# RoadSafe Machine Learning Subsystem
## AI-Powered Road Damage Detection & Accident Risk Assessment
### ML + HCI Project | IIIT Pune

---

## 1. Overview and Architecture

The RoadSafe machine learning subsystem comprises three distinct, decoupled modules:

```
                                    +------------------------------+
                                    |     Uploaded Road Image      |
                                    +--------------+---------------+
                                                   |
                                                   v
                                    +------------------------------+
                                    |   YOLO Road Damage Detector  |
                                    |    (RDD2022: D00,D10,D20,D40)|
                                    +--------------+---------------+
                                                   |
                                                   v
+-----------------------------+     +------------------------------+
|   Road Context Attributes   |     |   Extracted Defect Metrics   |
| (Traffic, Weather, Lighting)|     | (Defect counts, area, density|
+--------------+--------------+     +--------------+---------------+
               \                                   /
                \                                 /
                 v                               v
           +-------------------------------------------+
           |     Preliminary Road Risk Assessment      |
           |      (Explainable Multi-factor Model)     |
           +---------------------+---------------------+
                                 |
                                 v
           +-------------------------------------------+
           | Preliminary Risk Category (Low, Med, High)|
           |  Score (0-100), Explanations, Actions     |
           +-------------------------------------------+

-------------------------------------------------------------------------
[SEPARATE TABULAR EXPERIMENT]
+------------------------------------+      +---------------------------+
|    US Accidents Tabular Records    | ---> | Random Forest & LogReg    |
| (Weather, Junction, Signals, etc.) |      | Crash Severity Classifier |
+------------------------------------+      +---------------------------+
```

---

## 2. Dataset 1: RDD2022 Road Damage Detection

- **Source:** [Kaggle RDD2022 Dataset](https://www.kaggle.com/datasets/aliabdelmenam/rdd-2022)
- **Research Paper:** Arya et al., *Crowdsensing-based Road Damage Detection, Challenge, and Benchmark*, [arXiv:2209.08538](https://arxiv.org/abs/2209.08538)
- **Classes:**
  - **D00:** Longitudinal Cracks (Parallel to traffic flow)
  - **D10:** Transverse Cracks (Perpendicular to traffic flow)
  - **D20:** Alligator Cracks (Fatigue structural network cracks)
  - **D40:** Potholes (Structural bowl-shaped depressions)

### Workflow Scripts

1. **Dataset Inspection:**
   ```bash
   python ml/data/inspect_rdd2022.py --dir data/rdd2022
   ```
   Validates image and annotation file pairs, computes class frequencies, identifies corrupt XML files, and outputs `ml/artifacts/reports/rdd2022_inspection_report.json`.

2. **Dataset Preparation & Conversion to YOLO:**
   ```bash
   python ml/data/prepare_rdd2022.py --source data/rdd2022 --output data/rdd2022_yolo
   ```
   Converts Pascal VOC bounding boxes to normalized YOLO format `(cls xc yc w h)`, builds non-leaking train (70%) / val (20%) / test (10%) splits, and writes `rdd2022.yaml`.

3. **Detector Training:**
   ```bash
   python ml/src/train_detector.py --data data/rdd2022_yolo/rdd2022.yaml --epochs 30 --batch 16 --model yolov8n.pt --device cpu
   ```
   Trains YOLOv8 on the dataset, saves best checkpoint to `ml/artifacts/weights/best.pt`, and records validation metrics (mAP50, mAP50-95, precision, recall) in `ml/artifacts/reports/detector_training_report.json`.

4. **Inference & Bounding Box Prediction:**
   ```bash
   python ml/src/predict_damage.py --image path/to/road.jpg --weights ml/artifacts/weights/best.pt --conf 0.25
   ```
   Annotates detected bounding boxes and class tags, extracting geometric features.

5. **Demo Weights Setup (Quick Evaluation):**
   ```bash
   python scripts/setup_demo_weights.py
   ```
   Initializes an operational lightweight YOLO checkpoint at `ml/artifacts/weights/best.pt` for local end-to-end testing without downloading the full multi-gigabyte dataset.

---

## 3. Dataset 2: US Accidents Analysis & Severity Classification

- **Source:** [Kaggle US Accidents Dataset](https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents)
- **Paper:** Moosavi et al., *A Countrywide Traffic Accident Dataset*, 2019.

### Critical Distinction
> **IMPORTANT:** The US Accidents model is a tabular classifier trained on historical crash records to predict **Accident Severity** (Severity 1-4 / High vs Low Severity) from atmospheric and roadway infrastructure features (signals, junctions, visibility, precipitation).
> 
> **It DOES NOT predict the probability of an accident occurring from an uploaded road image.** Do not pair random RDD2022 images with accident severity labels.

### Workflow Scripts

1. **Data Preprocessing & Feature Engineering:**
   ```bash
   python ml/data/prepare_us_accidents.py --sample 50000
   ```
   Supports chunked streaming to prevent memory exhaustion, imputes missing sensor values, encodes infrastructure indicators (`Traffic_Signal`, `Junction`, `Crossing`), engineers time components (`Hour`, `DayOfWeek`, `Is_Night`), and removes leakage columns.

2. **Model Training:**
   ```bash
   python ml/src/train_accident_model.py
   ```
   Trains:
   - **Random Forest Classifier** (`n_estimators=100`, `class_weight='balanced'`)
   - **Logistic Regression Classifier** (StandardScaler, balanced)
   
   Saves trained model bundle to `ml/artifacts/models/accident_models.pkl` and training metrics to `ml/artifacts/reports/accident_training_report.json`.

3. **Hold-out Evaluation:**
   ```bash
   python ml/src/evaluate_models.py
   ```
   Outputs ROC-AUC, Macro F1, precision, recall, and confusion matrix to `ml/artifacts/reports/accident_model_evaluation.json`.

---

## 4. Road Risk Assessment Module

Located in `ml/src/road_risk_assessment.py`:

Combines:
1. **Physical Surface Defects:** Pothole count, crack categories (alligator, transverse, longitudinal), total affected surface area coverage percentage.
2. **Operational Context:** Traffic volume (Low, Med, High), Weather (Clear, Cloudy, Rain, Fog), Lighting (Night, Evening, Day, Morning), Road classification (Highway, Urban Road, Rural Road, Intersection, Residential).

### Output
- Preliminary Risk Category: **Low**, **Medium**, or **High**
- Numeric Score: **0 to 100**
- Explainable Factor Breakdown (`why_points`)
- Actionable Maintenance Recommendation (`recommended_action`)

### Limitations & Ethical HCI Disclosures
1. **2D Optical RGB Imagery:** Cannot infer physical 3D pothole depth, volumetric crater loss, or subgrade structural water washout.
2. **Preliminary Engineering Assessment:** Evaluates road maintenance urgency, **not** an empirical collision probability.
3. **Environmental Occlusions:** Water puddles, night glare, snow cover, or vehicle occlusions may suppress visual detection recall.
