import io
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.seed import seed_database

client = TestClient(app)


@pytest.fixture(autouse=True)
def ensure_db():
    seed_database()


def test_health_check():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "service" in data


def test_model_status():
    res = client.get("/api/model-status")
    assert res.status_code == 200
    data = res.json()
    assert "detector" in data
    assert "accident_severity_model" in data
    assert "preliminary_risk_assessment" in data


def test_analytics_summary():
    res = client.get("/api/analytics/summary")
    assert res.status_code == 200
    data = res.json()
    assert "total_inspected" in data
    assert "attention_required" in data
    assert "high_risk_count" in data
    assert data["total_inspected"] >= 8


def test_risk_map_endpoint():
    res = client.get("/api/risk-map")
    assert res.status_code == 200
    data = res.json()
    assert "locations" in data
    assert len(data["locations"]) >= 8
    first = data["locations"][0]
    assert "name" in first
    assert "risk" in first
    assert "x" in first
    assert "y" in first


def test_inspections_list_and_filter():
    res = client.get("/api/inspections")
    assert res.status_code == 200
    data = res.json()
    assert "inspections" in data
    assert data["total"] >= 8

    # Filter by risk
    res_high = client.get("/api/inspections?risk=high")
    assert res_high.status_code == 200
    highs = res_high.json()["inspections"]
    assert all(i["risk"] == "high" for i in highs)


def test_inspection_detail_and_not_found():
    # Existing record from seed
    res = client.get("/api/inspections/INSP-20261024-001")
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "MG Road"

    # Non-existent
    res_404 = client.get("/api/inspections/NON_EXISTENT_ID")
    assert res_404.status_code == 404


def test_analyze_invalid_file_type():
    file_content = b"Not an image file"
    files = {"file": ("test.txt", io.BytesIO(file_content), "text/plain")}
    res = client.post("/api/analyze", files=files, data={"road_name": "Test Road"})
    assert res.status_code == 400
    assert "Invalid file type" in res.text


def test_analyze_empty_file():
    files = {"file": ("empty.jpg", io.BytesIO(b""), "image/jpeg")}
    res = client.post("/api/analyze", files=files, data={"road_name": "Test Road"})
    assert res.status_code == 400
    assert "empty" in res.text.lower()
