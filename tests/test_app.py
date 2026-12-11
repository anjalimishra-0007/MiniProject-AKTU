"""
Automated test suite for the Student Performance Prediction System.
Covers ML predictor, SQLite persistence, FastAPI endpoints, batch CSV upload,
and Excel/CSV report export.
"""

from pathlib import Path
from fastapi.testclient import TestClient

from app import DATA_DIR, app
from database import init_db
from ml.predictor import StudentPerformancePredictor


def test_ml_predictor_profiles():
    pred = StudentPerformancePredictor()
    high = pred.predict_one(
        {
            "attendance_pct": 94.0,
            "study_hours": 30.0,
            "previous_cgpa": 9.2,
            "internal_marks": 28.0,
            "assignment_score": 19.0,
            "lab_score": 19.0,
            "backlogs": 0,
            "extracurricular": 1,
        }
    )
    risk = pred.predict_one(
        {
            "attendance_pct": 48.0,
            "study_hours": 5.0,
            "previous_cgpa": 4.8,
            "internal_marks": 9.0,
            "assignment_score": 6.0,
            "lab_score": 7.0,
            "backlogs": 3,
            "extracurricular": 0,
        }
    )
    assert high["predicted_score"] >= 80.0
    assert high["risk_level"] == "High Performer"
    assert risk["predicted_score"] < 50.0
    assert risk["risk_level"] == "At-Risk"
    assert len(risk["recommendations"]) >= 3


def test_api_end_to_end(tmp_path: Path):
    init_db()
    with TestClient(app) as client:
        # Health & home page
        assert client.get("/api/health").status_code == 200
        home = client.get("/")
        assert home.status_code == 200
        assert "Student Performance Prediction System" in home.text

        # Predict & save
        res = client.post(
            "/api/predict",
            json={
                "roll_no": "TEST-9901",
                "name": "Test Student",
                "branch": "CSE (AIML)",
                "semester": 7,
                "attendance_pct": 85.0,
                "study_hours": 20.0,
                "previous_cgpa": 8.4,
                "internal_marks": 25.0,
                "assignment_score": 17.0,
                "lab_score": 18.0,
                "backlogs": 0,
                "extracurricular": 1,
                "save_record": True,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["record_id"] is not None
        assert data["predicted_score"] > 70.0
        record_id = data["record_id"]

        # Records retrieval
        recs = client.get("/api/records?search=TEST-9901").json()
        assert any(r["roll_no"] == "TEST-9901" for r in recs["records"])

        # Metrics endpoint
        metrics = client.get("/api/metrics").json()
        assert metrics["dataset_size"] == 600
        assert len(metrics["classifier_comparison"]) == 5

        # Batch upload
        sample_csv = (DATA_DIR / "sample_batch.csv").read_bytes()
        batch_res = client.post(
            "/api/predict/batch?save_records=false",
            files={"file": ("sample_batch.csv", sample_csv, "text/csv")},
        )
        assert batch_res.status_code == 200
        assert batch_res.json()["count"] == 15

        # Excel & CSV exports
        excel_res = client.get("/api/export/excel")
        assert excel_res.status_code == 200
        assert excel_res.content[:2] == b"PK"  # ZIP-based xlsx signature

        csv_res = client.get("/api/export/csv")
        assert csv_res.status_code == 200
        assert "roll_no" in csv_res.text

        # Cleanup created test record
        del_res = client.delete(f"/api/records/{record_id}")
        assert del_res.status_code == 200
