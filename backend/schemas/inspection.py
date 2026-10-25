from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class InspectionItem(BaseModel):
    id: str
    created_at: Optional[str]
    date: str
    updated: str
    name: str
    area: str
    latitude: Optional[float]
    longitude: Optional[float]
    x: float
    y: float
    roadType: str
    condition: str
    conditionLevel: str
    risk: str
    score: int
    potholes: int
    cracks: int
    longitudinal_cracks: int
    transverse_cracks: int
    alligator_cracks: int
    affected: float
    original_image: str
    image: str
    ctx: Dict[str, str]
    why: List[str]
    action: str
    status: str
    assessment_method: str
    model_version: str


class RiskMapResponse(BaseModel):
    total: int
    locations: List[Dict[str, Any]]


class AnalyticsSummary(BaseModel):
    total_inspected: int
    attention_required: int
    high_risk_count: int
    recent_reports_count: int
    potholes_total: int
    cracks_total: int
