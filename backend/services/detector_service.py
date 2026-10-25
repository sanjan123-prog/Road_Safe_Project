import os
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
from ml.src.predict_damage import RoadDamageDetector
from ml.src.extract_features import extract_damage_features
from ml.src.road_risk_assessment import assess_road_risk

# Singleton instance
_detector: Optional[RoadDamageDetector] = None


def get_detector() -> RoadDamageDetector:
    global _detector
    if _detector is None:
        _detector = RoadDamageDetector()
    return _detector


def reload_detector():
    global _detector
    _detector = RoadDamageDetector()
    return _detector


def process_road_analysis(
    image_bytes: bytes,
    filename: str,
    road_type: str = "Urban Road",
    traffic: str = "Medium",
    weather: str = "Clear",
    time_of_day: str = "Day",
    road_name: str = "Uploaded Road",
    area: str = "Zone 1",
    map_x: float = 50.0,
    map_y: float = 50.0,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    conf_threshold: float = 0.12
) -> Dict[str, Any]:
    """
    Validates uploaded image and executes damage detection & risk assessment.
    Raises RuntimeError if model weights are missing or uninitialized.
    """
    detector = get_detector()
    
    if not detector.is_loaded():
        status = detector.get_status()
        raise RuntimeError(
            f"Road damage model weights unavailable: {status['message']}"
        )

    # Save original uploaded image
    upload_dir = PROJECT_ROOT / "uploads" / "originals"
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    ext = Path(filename).suffix.lower() or ".jpg"
    unique_id = uuid.uuid4().hex[:10]
    saved_orig_name = f"road_{unique_id}{ext}"
    orig_path = upload_dir / saved_orig_name

    with open(orig_path, "wb") as f:
        f.write(image_bytes)

    # Run YOLO detection
    pred_res = detector.predict(
        image_path=str(orig_path),
        conf_threshold=conf_threshold,
        save_annotated=True
    )

    features = pred_res["features"]
    annotated_path = pred_res["annotated_image_path"]

    # Compute road risk assessment
    risk_res = assess_road_risk(
        features=features,
        road_type=road_type,
        traffic=traffic,
        weather=weather,
        time_of_day=time_of_day
    )

    # Relative paths for web serving
    rel_orig = f"/uploads/originals/{saved_orig_name}"
    annotated_filename = Path(annotated_path).name if annotated_path else saved_orig_name
    rel_annotated = f"/uploads/annotated/{annotated_filename}"

    return {
        "features": features,
        "risk": risk_res,
        "original_image_url": rel_orig,
        "annotated_image_url": rel_annotated,
        "model_version": pred_res["model_version"],
        "weights_used": pred_res["weights_used"]
    }
