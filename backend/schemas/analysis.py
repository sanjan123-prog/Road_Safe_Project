from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    label: str
    class_id: Optional[int] = None
    confidence: float
    bbox: List[float]
    area_pct: float


class FeatureSummary(BaseModel):
    total_detections: int
    potholes: int
    cracks: int
    longitudinal_cracks: int
    transverse_cracks: int
    alligator_cracks: int
    other_damages: int
    affected_area_pct: float
    max_defect_area_pct: float
    average_confidence: float
    bounding_boxes: List[BoundingBox] = []


class RiskAssessment(BaseModel):
    risk_category: str
    risk_score: int
    condition_level: str
    condition_label: str
    status_note: str
    why_points: List[str]
    recommended_action: str
    assessment_method: str
    limitations: List[str]


class AnalysisResponse(BaseModel):
    inspection_id: Optional[str] = None
    road_name: str
    area: str
    road_type: str
    traffic: str
    weather: str
    time_of_day: str
    image_url: str
    annotated_image_url: Optional[str] = None
    model_version: str
    weights_available: bool
    features: FeatureSummary
    risk: RiskAssessment
