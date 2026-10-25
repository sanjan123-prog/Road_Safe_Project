import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, List
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from backend.database.connection import get_db
from backend.database.models import Inspection
from backend.services.detector_service import get_detector, process_road_analysis
from backend.schemas.analysis import AnalysisResponse
from backend.schemas.inspection import AnalyticsSummary, RiskMapResponse

router = APIRouter(prefix="/api", tags=["RoadSafe Core APIs"])

ALLOWED_MIME_TYPES = {
    "image/jpeg", "image/png", "image/jpg", "image/webp", "image/bmp",
    "image/pjpeg", "image/jfif", "application/octet-stream"
}
VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".jfif"}
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB limit


@router.get("/health")
def get_health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "RoadSafe API",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0"
    }


@router.get("/model-status")
def get_model_status():
    """Returns runtime status of ML models."""
    detector = get_detector()
    det_status = detector.get_status()
    
    # Check accident model artifact
    acc_artifact = Path("ml/artifacts/models/accident_models.pkl")
    acc_status = {
        "loaded": acc_artifact.exists(),
        "path": str(acc_artifact) if acc_artifact.exists() else None,
        "type": "Scikit-Learn Classifier (Random Forest & Logistic Regression)",
        "task": "Accident Severity Classification (US Accidents)",
        "message": "Model trained and available" if acc_artifact.exists() else "Not trained yet. Run python ml/src/train_accident_model.py"
    }

    return {
        "detector": det_status,
        "accident_severity_model": acc_status,
        "preliminary_risk_assessment": {
            "status": "operational",
            "type": "Multi-Factor Rule-based Engineering Model v1.0",
            "description": "Combines detected damage features with roadway context."
        }
    }


@router.post("/analyze")
async def analyze_road_image(
    file: UploadFile = File(...),
    road_type: str = Form("Urban Road"),
    traffic: str = Form("Medium"),
    weather: str = Form("Clear"),
    time_of_day: str = Form("Day"),
    road_name: str = Form("Uploaded Road"),
    area: str = Form("Inspection Sector"),
    map_x: float = Form(50.0),
    map_y: float = Form(50.0),
    conf_threshold: float = Form(0.12),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    save_to_history: bool = Form(True),
    db: Session = Depends(get_db)
):
    """
    Main image analysis endpoint.
    Runs YOLO road damage detection, extracts features, calculates risk, and saves record.
    """
    # 1. Validate file format and extension
    file_ext = Path(file.filename or "").suffix.lower()
    is_valid_type = (file.content_type in ALLOWED_MIME_TYPES) or (file_ext in VALID_EXTENSIONS)
    if not is_valid_type:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{file_ext or file.content_type}'. Please upload a JPG, JPEG, PNG, or WEBP image."
        )

    # 2. Read bytes and check size
    image_bytes = await file.read()
    if len(image_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(image_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="File size exceeds maximum allowable limit of 25 MB.")

    # 3. Check detector readiness
    detector = get_detector()
    if not detector.is_loaded():
        status = detector.get_status()
        raise HTTPException(
            status_code=422,
            detail={
                "error": "MODEL_WEIGHTS_NOT_FOUND",
                "message": status["message"],
                "expected_path": status["expected_path"],
                "resolution": "Run 'python ml/src/train_detector.py' or 'python scripts/setup_demo_weights.py' to generate/place model weights."
            }
        )

    # 4. Execute ML Inference & Risk Assessment
    try:
        analysis = process_road_analysis(
            image_bytes=image_bytes,
            filename=file.filename or "upload.jpg",
            road_type=road_type,
            traffic=traffic,
            weather=weather,
            time_of_day=time_of_day,
            road_name=road_name,
            area=area,
            map_x=map_x,
            map_y=map_y,
            latitude=latitude,
            longitude=longitude,
            conf_threshold=conf_threshold
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Inference error: {str(e)}")

    features = analysis["features"]
    risk = analysis["risk"]

    # 5. Persist to SQLite Database
    inspection_id = f"INSP-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    
    if save_to_history:
        try:
            inspection = Inspection(
                id=inspection_id,
                created_at=datetime.now(timezone.utc),
                road_name=road_name,
                area=area,
                latitude=latitude,
                longitude=longitude,
                map_x=float(map_x),
                map_y=float(map_y),
                road_type=road_type,
                traffic=traffic,
                weather=weather,
                time_of_day=time_of_day,
                original_image_path=analysis["original_image_url"],
                annotated_image_path=analysis["annotated_image_url"],
                potholes_count=features["potholes"],
                cracks_count=features["cracks"],
                longitudinal_cracks_count=features["longitudinal_cracks"],
                transverse_cracks_count=features["transverse_cracks"],
                alligator_cracks_count=features["alligator_cracks"],
                other_damages_count=features["other_damages"],
                total_damages_count=features["total_detections"],
                affected_area_pct=features["affected_area_pct"],
                condition_level=risk["condition_level"],
                condition_label=risk["condition_label"],
                risk_category=risk["risk_category"],
                risk_score=risk["risk_score"],
                assessment_method=risk["assessment_method"],
                model_version=analysis["model_version"],
                why_points_json=json.dumps(risk["why_points"]),
                recommended_action=risk["recommended_action"],
                status="pending"
            )
            db.add(inspection)
            db.commit()
            db.refresh(inspection)
        except Exception as e:
            db.rollback()
            print(f"Warning: Failed to save inspection record: {e}")

    return {
        "inspection_id": inspection_id,
        "name": road_name,
        "area": area,
        "image": analysis["annotated_image_url"],
        "original_image": analysis["original_image_url"],
        "condition": {
            "potholes": features["potholes"],
            "cracks": features["cracks"],
            "affected": features["affected_area_pct"],
            "level": risk["condition_level"],
            "label": risk["condition_label"]
        },
        "score": risk["risk_score"],
        "risk": risk["risk_category"],
        "ctx": {
            "traffic": traffic,
            "weather": weather,
            "time": time_of_day,
            "roadType": road_type
        },
        "why": risk["why_points"],
        "action": risk["recommended_action"],
        "model_version": analysis["model_version"],
        "assessment_method": risk["assessment_method"],
        "limitations": risk["limitations"]
    }


@router.get("/inspections")
def list_inspections(
    risk: Optional[str] = Query(None, description="Filter by risk: low, med, high"),
    road_type: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Retrieves stored inspections with optional filtering and pagination."""
    query = db.query(Inspection)

    if risk and risk.lower() != "all":
        query = query.filter(Inspection.risk_category == risk.lower())
    if road_type and road_type.lower() != "all":
        query = query.filter(Inspection.road_type == road_type)
    if search:
        s = f"%{search.strip().lower()}%"
        query = query.filter(
            (Inspection.road_name.ilike(s)) | (Inspection.area.ilike(s))
        )

    total_count = query.count()
    records = query.order_by(desc(Inspection.created_at)).offset(offset).limit(limit).all()

    return {
        "total": total_count,
        "limit": limit,
        "offset": offset,
        "inspections": [r.to_dict() for r in records]
    }


@router.get("/inspections/{inspection_id}")
def get_inspection_detail(inspection_id: str, db: Session = Depends(get_db)):
    """Retrieves a single inspection by its ID."""
    rec = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Inspection not found")
    return rec.to_dict()


@router.delete("/inspections/{inspection_id}")
def delete_inspection(inspection_id: str, db: Session = Depends(get_db)):
    """Deletes an inspection record."""
    rec = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Inspection not found")
    db.delete(rec)
    db.commit()
    return {"message": "Inspection deleted successfully", "id": inspection_id}


@router.get("/risk-map")
def get_risk_map_data(db: Session = Depends(get_db)):
    """Provides coordinates, defect metrics, and risk levels for map rendering."""
    records = db.query(Inspection).order_by(desc(Inspection.created_at)).all()
    locations = [r.to_dict() for r in records]
    return {
        "total": len(locations),
        "locations": locations
    }


@router.get("/analytics/summary")
def get_analytics_summary(db: Session = Depends(get_db)):
    """Calculates live platform KPIs for the Overview screen."""
    total = db.query(Inspection).count()
    attention_required = db.query(Inspection).filter(
        Inspection.condition_level.in_(["med", "high"])
    ).count()
    high_risk = db.query(Inspection).filter(Inspection.risk_category == "high").count()

    seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
    recent = db.query(Inspection).filter(Inspection.created_at >= seven_days_ago).count()

    inspections = db.query(Inspection).all()
    potholes_sum = sum(i.potholes_count for i in inspections)
    cracks_sum = sum(i.cracks_count for i in inspections)

    return {
        "total_inspected": total,
        "attention_required": attention_required,
        "high_risk_count": high_risk,
        "recent_reports_count": recent,
        "potholes_total": potholes_sum,
        "cracks_total": cracks_sum
    }
