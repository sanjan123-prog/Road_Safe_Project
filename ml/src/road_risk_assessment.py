"""
Road Risk Assessment Module
RoadSafe: AI-Powered Road Damage Detection & Accident Risk Assessment

CRITICAL DISTINCTION:
This module computes an EXPLAINABLE, MULTI-FACTOR PRELIMINARY ROAD RISK CATEGORY.
It combines detected visual surface defects with environmental & operational roadway context.
It is an engineering assessment heuristic designed for road maintenance prioritization,
NOT an empirical probability calculation of a future traffic collision.
"""

from typing import Dict, List, Any


def assess_road_risk(
    features: Dict[str, Any],
    road_type: str = "Urban Road",
    traffic: str = "Medium",
    weather: str = "Clear",
    time_of_day: str = "Day"
) -> Dict[str, Any]:
    """
    Computes preliminary risk category (Low, Medium, High), numeric score (0-100),
    explainable factor breakdown, and actionable maintenance recommendation.
    
    Parameters:
    - features: Dict containing defect metrics (potholes, cracks, affected_area_pct, max_bbox_area_pct, etc.)
    - road_type: "Urban Road", "Highway", "Rural Road", "Residential Road", "Intersection", "Other"
    - traffic: "Low", "Medium", "High"
    - weather: "Clear", "Cloudy", "Rain", "Fog"
    - time_of_day: "Night", "Morning", "Day", "Evening"
    
    Returns structured risk evaluation dictionary.
    """
    potholes = int(features.get("potholes", 0))
    cracks = int(features.get("cracks", 0))
    longitudinal_cracks = int(features.get("longitudinal_cracks", 0))
    transverse_cracks = int(features.get("transverse_cracks", 0))
    alligator_cracks = int(features.get("alligator_cracks", 0))
    affected_pct = float(features.get("affected_area_pct", 0.0))
    
    # 1. Base Score from Physical Surface Defects (Weight: 50% max contribution)
    # Potholes pose immediate tire damage and sudden swerving hazards (14 pts each, up to 42)
    pothole_score = min(potholes * 14.0, 42.0)
    
    # Alligator cracks indicate base-layer structural fatigue (8 pts each)
    # Transverse & longitudinal cracks indicate thermal & load stress (4 pts each)
    crack_score = min((alligator_cracks * 8.0) + ((longitudinal_cracks + transverse_cracks) * 4.0) + (cracks * 3.0), 30.0)
    
    # Area penalty: surface area coverage exceeding 5% adds up to 18 points
    area_score = min(affected_pct * 1.5, 18.0)
    
    condition_base = pothole_score + crack_score + area_score
    condition_base = min(max(condition_base, 0.0), 65.0)

    # Determine condition level
    if potholes >= 2 or affected_pct >= 12.0 or condition_base >= 45:
        condition_level = "high"
        condition_label = "Multiple defects detected" if potholes >= 2 else "Severe surface damage"
    elif potholes == 1 or cracks >= 2 or affected_pct >= 5.0 or condition_base >= 22:
        condition_level = "med"
        condition_label = "Pothole detected" if potholes == 1 else "Surface cracking"
    else:
        condition_level = "low"
        condition_label = "Minor wear" if (cracks > 0 or affected_pct > 0) else "Good condition"

    # 2. Roadway Operational Context Adjustments (Weight: 50% max contribution)
    context_delta = 0.0
    why_points: List[str] = []

    # Defect observations
    if potholes > 0:
        why_points.append(
            f"Detected {potholes} pothole{'s' if potholes > 1 else ''} presenting abrupt tire impact and swerve hazard"
        )
    if alligator_cracks > 0:
        why_points.append(f"Observed {alligator_cracks} alligator/fatigue crack zone(s) signaling subsurface pavement degradation")
    elif cracks > 0:
        why_points.append(f"Detected {cracks} surface crack{'s' if cracks > 1 else ''} subject to water percolation and spalling")
    if affected_pct >= 10.0:
        why_points.append(f"High cumulative surface damage coverage ({affected_pct:.1f}% of inspected area)")

    # Traffic level adjustment
    if traffic.lower() == "high":
        context_delta += 14.0
        why_points.append("High vehicular volume elevates exposure frequency and risk of chain-reaction braking")
    elif traffic.lower() == "medium":
        context_delta += 6.0
        why_points.append("Moderate traffic density with constant vehicle passage")
    else:
        context_delta -= 4.0
        why_points.append("Low traffic conditions reduce immediate multi-vehicle conflict exposure")

    # Road type adjustment
    if road_type == "Highway":
        context_delta += 10.0
        why_points.append("High-speed highway travel amplifies consequence of sudden wheel drop or evasive maneuvers")
    elif road_type == "Intersection":
        context_delta += 8.0
        why_points.append("Intersection junction with frequent cross-traffic, turning movements, and braking zones")
    elif road_type == "Rural Road":
        context_delta += 5.0
        why_points.append("Rural road profile typically features unpaved shoulders and delayed emergency response")
    elif road_type == "Residential Road":
        context_delta -= 2.0
    
    # Weather conditions
    if weather.lower() == "rain":
        context_delta += 10.0
        why_points.append("Rain and wet asphalt severely decrease tire traction and can camouflage submerged potholes")
    elif weather.lower() == "fog":
        context_delta += 8.0
        why_points.append("Dense fog substantially reduces sight distance and forward stopping sight distance")
    elif weather.lower() == "cloudy":
        context_delta += 1.0
    else:  # Clear
        why_points.append("Clear ambient weather supports optimal pavement grip and visibility")

    # Time of day / lighting conditions
    if time_of_day.lower() == "night":
        context_delta += 8.0
        why_points.append("Nighttime ambient darkness compromises contrast perception of road surface anomalies")
    elif time_of_day.lower() == "evening":
        context_delta += 4.0
        why_points.append("Dusk/evening twilight reduces optical clarity during peak rush hours")
    elif time_of_day.lower() == "morning":
        context_delta += 2.0

    # 3. Final Combined Risk Score Calculation
    raw_score = condition_base + context_delta
    
    # Clamp score to 4 - 98 range
    final_score = int(round(min(max(raw_score, 4.0), 98.0)))

    # Categorize Risk
    if final_score >= 65:
        risk_category = "high"
        status_note = "This location exhibits a critical convergence of structural surface defects and elevated operational risk factors."
        recommended_action = "Prioritize for urgent on-site verification, hazard warning signage, and cold/hot-mix patch repair within 24-48 hours."
    elif final_score >= 35:
        risk_category = "med"
        status_note = "This location exhibits moderate wear or adverse operational conditions requiring scheduled monitoring."
        recommended_action = "Schedule preventive maintenance (crack sealing or localized milling) within 14-30 days to arrest deterioration."
    else:
        risk_category = "low"
        status_note = "This location currently displays sound pavement integrity with no dominant immediate risk indicators."
        recommended_action = "Maintain regular surveillance schedule; no immediate corrective intervention required."

    if not why_points:
        why_points.append("Pavement exhibits sound structural condition under benign environmental parameters")

    return {
        "risk_category": risk_category,  # "low", "med", "high"
        "risk_score": final_score,        # 0 - 100
        "condition_level": condition_level, # "low", "med", "high"
        "condition_label": condition_label,
        "status_note": status_note,
        "why_points": why_points,
        "recommended_action": recommended_action,
        "assessment_method": "Multi-factor Engineering Baseline Heuristic (RDD2022 Defect Weighting + Roadway Context v1.0)",
        "limitations": [
            "2D RGB image detection cannot measure true 3D pothole depth, volume, or structural subgrade erosion.",
            "Preliminary risk assessment evaluates road maintenance priority, NOT the absolute empirical probability of an accident.",
            "Visual occlusion by puddles, snow, shadows, or passing vehicles may affect detection recall."
        ]
    }
