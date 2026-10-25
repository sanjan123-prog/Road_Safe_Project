"""
Defect Feature Extraction Module
RoadSafe: AI-Powered Road Damage Detection & Accident Risk Assessment

Converts raw YOLO bounding box predictions into structured, interpretable engineering metrics.
"""

from typing import List, Dict, Any


# Standard RDD2022 Class Mappings
RDD_CLASSES = {
    0: "D00 - Longitudinal Crack",
    1: "D10 - Transverse Crack",
    2: "D20 - Alligator Crack",
    3: "D40 - Pothole"
}


def extract_damage_features(
    detections: List[Dict[str, Any]],
    img_width: int = 1280,
    img_height: int = 720
) -> Dict[str, Any]:
    """
    Extracts structured geometric and statistical features from detected road damages.

    Parameters:
    - detections: List of dicts, each with:
        'class_id': int (0=D00, 1=D10, 2=D20, 3=D40) or 'class_name': str
        'confidence': float (0.0 to 1.0)
        'bbox': [x1, y1, x2, y2] in pixel coordinates
    - img_width: image width in pixels
    - img_height: image height in pixels

    Returns:
    Dictionary containing aggregate defect counts, defect areas, percentages, and confidences.
    """
    total_img_area = max(float(img_width * img_height), 1.0)
    
    potholes = 0
    cracks = 0
    longitudinal_cracks = 0
    transverse_cracks = 0
    alligator_cracks = 0
    other_damages = 0
    
    total_defect_area_px = 0.0
    max_defect_area_px = 0.0
    confidences = []
    class_confidences = {
        "D00": [],
        "D10": [],
        "D20": [],
        "D40": [],
        "other": []
    }
    
    bbox_details = []

    for det in detections:
        cid = det.get("class_id")
        cname = str(det.get("class_name", "")).upper()
        conf = float(det.get("confidence", 0.0))
        bbox = det.get("bbox", [0, 0, 0, 0])
        
        confidences.append(conf)
        
        x1, y1, x2, y2 = bbox
        w = max(0.0, float(x2 - x1))
        h = max(0.0, float(y2 - y1))
        box_area = w * h
        total_defect_area_px += box_area
        max_defect_area_px = max(max_defect_area_px, box_area)
        
        is_pothole = (cid == 3) or ("D40" in cname) or ("POTHOLE" in cname)
        is_long = (cid == 0) or ("D00" in cname) or ("LONGITUDINAL" in cname)
        is_trans = (cid == 1) or ("D10" in cname) or ("TRANSVERSE" in cname)
        is_alligator = (cid == 2) or ("D20" in cname) or ("ALLIGATOR" in cname)
        is_crack = is_long or is_trans or is_alligator or ("CRACK" in cname)

        if is_pothole:
            potholes += 1
            class_confidences["D40"].append(conf)
            label = "Pothole (D40)"
        elif is_long:
            cracks += 1
            longitudinal_cracks += 1
            class_confidences["D00"].append(conf)
            label = "Longitudinal Crack (D00)"
        elif is_trans:
            cracks += 1
            transverse_cracks += 1
            class_confidences["D10"].append(conf)
            label = "Transverse Crack (D10)"
        elif is_alligator:
            cracks += 1
            alligator_cracks += 1
            class_confidences["D20"].append(conf)
            label = "Alligator Crack (D20)"
        elif is_crack:
            cracks += 1
            class_confidences["other"].append(conf)
            label = "Crack"
        else:
            other_damages += 1
            class_confidences["other"].append(conf)
            label = cname or "Other Defect"

        bbox_details.append({
            "label": label,
            "class_id": cid,
            "confidence": round(conf, 3),
            "bbox": [round(float(v), 1) for v in bbox],
            "area_pct": round((box_area / total_img_area) * 100.0, 2)
        })

    affected_pct = min(round((total_defect_area_px / total_img_area) * 100.0, 2), 100.0)
    max_defect_pct = min(round((max_defect_area_px / total_img_area) * 100.0, 2), 100.0)
    avg_conf = round(sum(confidences) / len(confidences), 3) if confidences else 0.0

    return {
        "total_detections": len(detections),
        "potholes": potholes,
        "cracks": cracks,
        "longitudinal_cracks": longitudinal_cracks,
        "transverse_cracks": transverse_cracks,
        "alligator_cracks": alligator_cracks,
        "other_damages": other_damages,
        "affected_area_pct": affected_pct,
        "max_defect_area_pct": max_defect_pct,
        "average_confidence": avg_conf,
        "bounding_boxes": bbox_details,
        "image_dimensions": {"width": img_width, "height": img_height}
    }
