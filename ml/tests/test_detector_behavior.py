import pytest
from ml.src.predict_damage import RoadDamageDetector


def test_missing_weights_behavior(tmp_path):
    # Non-existent weight file
    fake_weights = str(tmp_path / "non_existent.pt")
    detector = RoadDamageDetector(weights_path=fake_weights)
    
    # Must report not loaded if file doesn't exist
    assert not detector.is_loaded()
    
    status = detector.get_status()
    assert status["loaded"] is False
    assert "best.pt" in status["expected_path"]
    assert "train_detector.py" in status["message"]
    
    # Must raise RuntimeError on predict attempt, NEVER return fake boxes
    with pytest.raises(RuntimeError) as exc_info:
        detector.predict("dummy_image.jpg")
    
    assert "best.pt" in str(exc_info.value)
