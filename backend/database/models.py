import json
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, Text, DateTime
from backend.database.connection import Base


class Inspection(Base):
    __tablename__ = "inspections"

    id = Column(String(64), primary_key=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    # Location & Context
    road_name = Column(String(128), nullable=False)
    area = Column(String(128), nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    map_x = Column(Float, nullable=False, default=50.0)
    map_y = Column(Float, nullable=False, default=50.0)

    road_type = Column(String(64), nullable=False, default="Urban Road")
    traffic = Column(String(32), nullable=False, default="Medium")
    weather = Column(String(32), nullable=False, default="Clear")
    time_of_day = Column(String(32), nullable=False, default="Day")

    # Images
    original_image_path = Column(String(256), nullable=False)
    annotated_image_path = Column(String(256), nullable=True)

    # Damage Counts & Feature Extraction
    potholes_count = Column(Integer, default=0)
    cracks_count = Column(Integer, default=0)
    longitudinal_cracks_count = Column(Integer, default=0)
    transverse_cracks_count = Column(Integer, default=0)
    alligator_cracks_count = Column(Integer, default=0)
    other_damages_count = Column(Integer, default=0)
    total_damages_count = Column(Integer, default=0)
    affected_area_pct = Column(Float, default=0.0)

    # Risk Assessment
    condition_level = Column(String(16), default="low")  # low, med, high
    condition_label = Column(String(64), default="Low")
    risk_category = Column(String(16), default="low")  # low, med, high
    risk_score = Column(Integer, default=20)
    assessment_method = Column(String(128), default="Rule-based Multi-factor Preliminary Model v1.0")
    model_version = Column(String(64), default="YOLOv8-RDD2022-v1")
    why_points_json = Column(Text, default="[]")
    recommended_action = Column(Text, default="No immediate high-risk indicators require attention.")
    status = Column(String(32), default="pending")  # pending, reviewed

    def get_why_points(self):
        try:
            return json.loads(self.why_points_json) if self.why_points_json else []
        except Exception:
            return []

    def set_why_points(self, points):
        self.why_points_json = json.dumps(points or [])

    def to_dict(self):
        created_str = self.created_at.strftime("%b %d, %Y, %I:%M %p") if self.created_at else ""
        date_short = self.created_at.strftime("%b %d, %Y") if self.created_at else ""
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "date": date_short,
            "updated": created_str,
            "name": self.road_name,
            "area": self.area,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "x": self.map_x,
            "y": self.map_y,
            "roadType": self.road_type,
            "condition": self.condition_label,
            "conditionLevel": self.condition_level,
            "risk": self.risk_category,
            "score": self.risk_score,
            "potholes": self.potholes_count,
            "cracks": self.cracks_count,
            "longitudinal_cracks": self.longitudinal_cracks_count,
            "transverse_cracks": self.transverse_cracks_count,
            "alligator_cracks": self.alligator_cracks_count,
            "affected": round(self.affected_area_pct, 1),
            "original_image": self.original_image_path,
            "image": self.annotated_image_path or self.original_image_path,
            "ctx": {
                "traffic": self.traffic,
                "weather": self.weather,
                "time": self.time_of_day,
                "roadType": self.road_type
            },
            "why": self.get_why_points(),
            "action": self.recommended_action,
            "status": self.status,
            "assessment_method": self.assessment_method,
            "model_version": self.model_version
        }
