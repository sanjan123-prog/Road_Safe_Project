import pytest
from ml.src.extract_features import extract_damage_features


def test_empty_detections():
    features = extract_damage_features([], img_width=1280, img_height=720)
    assert features["total_detections"] == 0
    assert features["potholes"] == 0
    assert features["cracks"] == 0
    assert features["affected_area_pct"] == 0.0
    assert features["average_confidence"] == 0.0


def test_pothole_detection_extraction():
    detections = [
        {"class_id": 3, "class_name": "D40 - Pothole", "confidence": 0.88, "bbox": [100, 200, 300, 400]}
    ]
    features = extract_damage_features(detections, img_width=1000, img_height=1000)
    assert features["total_detections"] == 1
    assert features["potholes"] == 1
    assert features["cracks"] == 0
    # Box area: 200 * 200 = 40,000 / 1,000,000 = 4.0%
    assert features["affected_area_pct"] == 4.0
    assert features["average_confidence"] == 0.88


def test_multiple_mixed_defects():
    detections = [
        {"class_id": 0, "class_name": "D00 - Longitudinal Crack", "confidence": 0.75, "bbox": [10, 10, 50, 100]},
        {"class_id": 1, "class_name": "D10 - Transverse Crack", "confidence": 0.80, "bbox": [20, 20, 100, 40]},
        {"class_id": 2, "class_name": "D20 - Alligator Crack", "confidence": 0.70, "bbox": [50, 50, 150, 150]},
        {"class_id": 3, "class_name": "D40 - Pothole", "confidence": 0.95, "bbox": [200, 200, 300, 300]}
    ]
    features = extract_damage_features(detections, img_width=1000, img_height=1000)
    assert features["total_detections"] == 4
    assert features["potholes"] == 1
    assert features["cracks"] == 3
    assert features["longitudinal_cracks"] == 1
    assert features["transverse_cracks"] == 1
    assert features["alligator_cracks"] == 1
    assert features["average_confidence"] == 0.80
