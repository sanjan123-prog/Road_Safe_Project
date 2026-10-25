# RoadSafe
## AI-Powered Road Damage Detection & Accident Risk Assessment Platform
### ML + HCI Project | IIIT Pune

RoadSafe is an end-to-end Machine Learning and Human-Computer Interaction (HCI) platform designed to inspect road infrastructure, detect surface defects (potholes, transverse, longitudinal, and alligator cracks) using computer vision, contextualize damage features with environmental variables (traffic density, weather, lighting), and produce an explainable, multi-factor preliminary road-risk assessment for municipal authorities, maintenance teams, and transport operators.

---

## 1. Key Capabilities

- **Road Damage Object Detection:** YOLOv8 deep learning model trained on RDD2022 to identify potholes (D40) and crack formations (D00, D10, D20).
- **Geometric Feature Extraction:** Computes defect counts, bounding box areas, affected surface area percentages, and detection confidences.
- **Explainable Road Risk Assessment:** Evaluates physical damage alongside road type, traffic intensity, weather conditions, and time-of-day lighting to generate a transparent risk category (Low, Medium, High), risk score (0-100), factor explanation list, and recommended actions.
- **Accident Severity Classification (Separate Tabular ML Experiment):** Scikit-learn Random Forest and Logistic Regression models trained on US Accidents dataset to predict traffic accident severity given environmental and infrastructural features.
- **Interactive Map & Geographic Tracking:** Map-based visualization with risk-level filters (Low, Medium, High), road condition filters, and popovers displaying inspection metadata.
- **Inspection History & Persistence:** SQLite database storing inspection history with search, sorting, filtering, and JSON report export.
- **Original Frontend Preserved:** 100% of existing HTML, CSS, layouts, navigation, and interactions preserved and connected to a real FastAPI backend.

---

## 2. System Architecture

```
ml_hci_project/
├── index.html                   # Preserved original UI layout & screens
├── styles.css                   # Preserved design system & animations
├── script.js                   # Interactive UI logic wired to live backend
├── api.js                      # Clean, reusable REST API client
├── frontend_backup/            # Exact backup of original frontend
├── backend/                    # Python FastAPI application
│   ├── main.py                 # FastAPI application, static mounts & CORS
│   ├── api/
│   │   └── routes.py           # Endpoints: /analyze, /inspections, /risk-map, etc.
│   ├── database/
│   │   ├── connection.py       # SQLAlchemy engine & session factory
│   │   ├── models.py           # Inspection ORM model & serializers
│   │   └── seed.py             # Pre-seeding realistic inspection records
│   ├── schemas/                # Pydantic request/response schemas
│   ├── services/
│   │   └── detector_service.py # YOLO singleton & analysis pipeline
│   └── tests/                  # Backend pytest suite
├── ml/                         # Visible ML code repository
│   ├── README.md               # Detailed ML documentation
│   ├── config/
│   │   └── rdd2022_config.yaml # YOLO dataset configuration
│   ├── data/
│   │   ├── inspect_rdd2022.py  # Dataset validation & class balance audit
│   │   ├── prepare_rdd2022.py  # VOC XML to YOLO format converter
│   │   └── prepare_us_accidents.py # Tabular preprocessing & feature engineering
│   ├── src/
│   │   ├── train_detector.py   # YOLOv8 RDD2022 training pipeline
│   │   ├── predict_damage.py   # Bounding box inference & annotation
│   │   ├── extract_features.py # Defect feature extraction
│   │   ├── road_risk_assessment.py # Explainable multi-factor risk model
│   │   ├── train_accident_model.py # Random Forest & Logistic Regression
│   │   └── evaluate_models.py  # Model evaluation & confusion matrix
│   ├── artifacts/              # Weights, models, and evaluation reports
│   │   ├── models/             # accident_models.pkl
│   │   ├── reports/            # JSON metrics & training reports
│   │   └── weights/            # best.pt (YOLO weights)
│   └── tests/                  # ML test suite
├── scripts/
│   └── setup_demo_weights.py   # Lightweight YOLO initialization script
├── uploads/                    # Original and annotated user uploads
├── requirements.txt            # Python dependencies
├── pytest.ini                  # Pytest configuration
├── Dockerfile                  # Containerized deployment
├── Procfile                    # Cloud service deployment
└── README.md
```

---

## 3. Critical Methodological Distinction

To maintain academic and scientific integrity:

1. **RDD2022 Road Damage Detection & Preliminary Risk Assessment:**
   - Evaluates road pavement surface condition from an uploaded image.
   - Combines defect detections with operational context using an explainable engineering heuristic.
   - Outputs a **preliminary maintenance priority category**, NOT an empirical probability of a collision.

2. **US Accidents Tabular ML Model:**
   - Evaluates historical traffic accident records from Moosavi et al.
   - Predicts **Accident Severity** (e.g., Severe vs Minor) given atmospheric conditions, visibility, time, and road infrastructure (junctions, traffic signals).
   - **Does NOT predict accident probability at the location of an uploaded photo.** RDD2022 photos and US Accidents records are not artificially or incorrectly paired.

---

## 4. Local Setup and Installation

### Prerequisites
- Python 3.10+ (Tested on Python 3.13)
- Windows PowerShell or macOS/Linux Terminal

### 1. Clone Repository & Setup Virtual Environment
```powershell
# Windows
python -m venv venv
.\venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Initialize SQLite Database & Seed Data
```bash
python -m backend.database.seed
```

### 4. (Optional) Initialize YOLO Demo Weights
```bash
python scripts/setup_demo_weights.py
```
*Note: If model weights are not loaded, RoadSafe adheres to project instructions: it displays an informative message instructing the user to train or provide weights, and never returns fabricated detections.*

### 5. Start the Application
```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Open your browser at:
`http://localhost:8000`

---

## 5. Machine Learning Workflows

### Dataset 1: RDD2022 Road Damage Detection
- Download dataset: [Kaggle RDD2022](https://www.kaggle.com/datasets/aliabdelmenam/rdd-2022)
- Extract into `data/rdd2022`

```bash
# 1. Inspect dataset structure and class distribution
python ml/data/inspect_rdd2022.py --dir data/rdd2022

# 2. Convert VOC XML annotations to YOLO format with clean train/val/test splits
python ml/data/prepare_rdd2022.py --source data/rdd2022 --output data/rdd2022_yolo

# 3. Train YOLOv8 object detector
python ml/src/train_detector.py --data data/rdd2022_yolo/rdd2022.yaml --epochs 30 --batch 16 --device cpu

# 4. Predict on a single image
python ml/src/predict_damage.py --image uploads/sample.jpg --weights ml/artifacts/weights/best.pt
```

### Dataset 2: US Accidents Crash Severity Modeling
- Download dataset: [Kaggle US Accidents](https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents)
- Place CSV at `data/us_accidents/US_Accidents_March23.csv` (or use the built-in generator if raw file is not present)

```bash
# 1. Preprocess tabular data with chunking and feature engineering
python ml/data/prepare_us_accidents.py --sample 50000

# 2. Train Random Forest & Logistic Regression models
python ml/src/train_accident_model.py

# 3. Evaluate models on holdout data
python ml/src/evaluate_models.py
```

---

## 6. Running Tests

Execute the full automated test suite:
```bash
python -m pytest
```

Test coverage includes:
- Dataset annotation conversion and bounding box normalization
- Feature extraction with empty and multi-defect inputs
- Missing model weights handling and non-fabrication guarantees
- Explainable road-risk assessment heuristics
- US Accidents data preparation and leakage prevention
- FastAPI backend endpoints (health, model status, analyze, inspections, risk map, KPIs)
- SQLite database persistence

---

## 7. REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health status and timestamp |
| `GET` | `/api/model-status` | Status of YOLO detector & accident models |
| `POST` | `/api/analyze` | Multipart upload for road damage inference & risk scoring |
| `GET` | `/api/inspections` | List inspection records with filtering & search |
| `GET` | `/api/inspections/{id}` | Retrieve details for a specific inspection |
| `DELETE` | `/api/inspections/{id}` | Remove an inspection record |
| `GET` | `/api/risk-map` | Geographic coordinates and metrics for map rendering |
| `GET` | `/api/analytics/summary`| Live platform KPIs for Overview screen |

---

## 8. Deployment Options (Free Hosting)

### Option A: Render (Web Service)
1. Fork or push this repository to GitHub.
2. Link the repository on [Render](https://render.com).
3. Select **Web Service**, runtime **Python 3** or **Docker**.
4. Set Build Command: `pip install -r requirements.txt && python -m backend.database.seed`
5. Set Start Command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`

### Option B: Hugging Face Spaces (Docker)
1. Create a new Space on [Hugging Face Spaces](https://huggingface.co/spaces).
2. Choose **Docker** SDK.
3. Push the repository containing `Dockerfile` directly to your Space.

---

## 9. Limitations & Ethical HCI Considerations

1. **2D RGB Optical Constraints:** Monocular RGB cameras cannot measure physical pothole depth or sub-surface cavitation.
2. **Preliminary Engineering Assessment:** The computed risk score prioritizes maintenance resources; it is not an actuarial probability of an imminent crash.
3. **Environmental Occlusions:** Deep puddles, heavy snow, low-angle sunlight glare, or vehicle obstructions may prevent visible surface cracks from being detected.

---

## 10. References

- Arya, D., et al. (2022). *Crowdsensing-based Road Damage Detection, Challenge, and Benchmark (RDD2022)*. [arXiv:2209.08538](https://arxiv.org/abs/2209.08538)
- Moosavi, S., et al. (2019). *A Countrywide Traffic Accident Dataset*. arXiv:1906.05409
- Ultralytics YOLOv8: https://github.com/ultralytics/ultralytics
- FastAPI: https://fastapi.tiangolo.com/
