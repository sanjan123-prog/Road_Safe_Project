import pytest
from ml.src.road_risk_assessment import assess_road_risk


def test_benign_road_condition():
    features = {
        "potholes": 0,
        "cracks": 0,
        "affected_area_pct": 0.0
    }
    res = assess_road_risk(
        features=features,
        road_type="Residential Road",
        traffic="Low",
        weather="Clear",
        time_of_day="Day"
    )
    assert res["risk_category"] == "low"
    assert res["condition_level"] == "low"
    assert res["risk_score"] < 35
    assert len(res["why_points"]) > 0
    assert len(res["limitations"]) > 0


def test_high_risk_hazardous_condition():
    features = {
        "potholes": 3,
        "cracks": 2,
        "alligator_cracks": 1,
        "affected_area_pct": 14.5
    }
    res = assess_road_risk(
        features=features,
        road_type="Highway",
        traffic="High",
        weather="Rain",
        time_of_day="Night"
    )
    assert res["risk_category"] == "high"
    assert res["condition_level"] == "high"
    assert res["risk_score"] >= 65
    assert any("pothole" in p.lower() for p in res["why_points"])
    assert any("rain" in p.lower() for p in res["why_points"])


def test_moderate_surface_cracking():
    features = {
        "potholes": 0,
        "cracks": 3,
        "longitudinal_cracks": 2,
        "transverse_cracks": 1,
        "affected_area_pct": 6.0
    }
    res = assess_road_risk(
        features=features,
        road_type="Urban Road",
        traffic="Medium",
        weather="Cloudy",
        time_of_day="Day"
    )
    assert res["risk_category"] in ["med", "low"]
    assert res["condition_level"] == "med"
