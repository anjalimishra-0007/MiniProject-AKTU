"""
FastAPI web server for the Student Performance Prediction System.
Serves the interactive dashboard UI and REST API endpoints for single/batch
prediction, SQLite record management, analytics, and Excel/CSV report export.
"""

import csv
import io
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from database import (
    build_excel_report,
    delete_prediction,
    get_dashboard_summary,
    init_db,
    list_predictions,
    save_student_prediction,
    seed_initial_records,
)
from ml.predictor import StudentPerformancePredictor

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

predictor = StudentPerformancePredictor()
_db_ready = False


def ensure_db_ready() -> None:
    global _db_ready
    if not _db_ready:
        init_db()
        seed_initial_records(predictor)
        _db_ready = True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_db_ready()
    yield


app = FastAPI(
    title="Student Performance Prediction System",
    description="ML-powered academic analytics and performance prediction web platform",
    version="1.0.0",
    lifespan=lifespan,
)

STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class PredictRequest(BaseModel):
    roll_no: str = Field(..., min_length=2, max_length=30)
    name: str = Field(..., min_length=2, max_length=80)
    branch: str = Field(default="CSE", max_length=30)
    semester: int = Field(default=7, ge=1, le=8)
    attendance_pct: float = Field(..., ge=0.0, le=100.0)
    study_hours: float = Field(..., ge=0.0, le=80.0)
    previous_cgpa: float = Field(..., ge=0.0, le=10.0)
    internal_marks: float = Field(..., ge=0.0, le=30.0)
    assignment_score: float = Field(..., ge=0.0, le=20.0)
    lab_score: float = Field(..., ge=0.0, le=20.0)
    backlogs: int = Field(default=0, ge=0, le=15)
    extracurricular: int = Field(default=0, ge=0, le=1)
    save_record: bool = Field(default=True)


@app.get("/", response_class=HTMLResponse)
def serve_home():
    ensure_db_ready()
    index_path = TEMPLATES_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend template not found.")
    return HTMLResponse(content=index_path.read_text(encoding="utf-8"))


@app.get("/api/health")
def health_check():
    ensure_db_ready()
    return {"status": "ok", "model": predictor.artifacts["classifier_name"]}


@app.post("/api/predict")
def predict_student(req: PredictRequest):
    ensure_db_ready()
    payload = req.model_dump()
    result = predictor.predict_one(payload)
    record_id = None
    if req.save_record:
        record_id = save_student_prediction({**payload, **result})
    return {
        "record_id": record_id,
        "student": {
            "roll_no": req.roll_no,
            "name": req.name,
            "branch": req.branch,
            "semester": req.semester,
        },
        **result,
    }


@app.post("/api/predict/batch")
async def predict_batch_csv(
    file: UploadFile = File(...),
    save_records: bool = Query(default=True),
):
    ensure_db_ready()
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    content = await file.read()
    try:
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        fieldnames = reader.fieldnames or []
        rows = list(reader)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {exc}") from exc

    required = set(predictor.feature_cols)
    missing = sorted(required - set(fieldnames))
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"CSV is missing required feature columns: {', '.join(missing)}",
        )

    if not rows:
        raise HTTPException(status_code=400, detail="Uploaded CSV contains no student rows.")

    for idx, r in enumerate(rows):
        if not r.get("roll_no"):
            r["roll_no"] = f"BATCH-{idx+1:03d}"
        if not r.get("name"):
            r["name"] = f"Student {idx+1}"
        if not r.get("branch"):
            r["branch"] = "CSE"
        if not r.get("semester"):
            r["semester"] = 7

    try:
        predictions = predictor.predict_batch(rows)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid numeric values in CSV: {exc}") from exc

    if save_records:
        for rec in predictions:
            save_student_prediction(rec)

    risk_summary = {"High Performer": 0, "Average": 0, "At-Risk": 0}
    for p in predictions:
        risk_summary[p["risk_level"]] = risk_summary.get(p["risk_level"], 0) + 1

    avg_score = round(sum(p["predicted_score"] for p in predictions) / len(predictions), 2)
    return {
        "count": len(predictions),
        "average_predicted_score": avg_score,
        "risk_summary": risk_summary,
        "predictions": predictions,
    }


@app.get("/api/records")
def get_records(
    search: Optional[str] = None,
    branch: Optional[str] = None,
    risk_level: Optional[str] = None,
):
    ensure_db_ready()
    records = list_predictions(search=search, branch=branch, risk_level=risk_level)
    summary = get_dashboard_summary()
    return {"summary": summary, "records": records}


@app.delete("/api/records/{record_id}")
def remove_record(record_id: int):
    ensure_db_ready()
    deleted = delete_prediction(record_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Prediction record not found.")
    return {"deleted": True, "id": record_id}


@app.get("/api/metrics")
def get_metrics():
    return predictor.get_metrics()


@app.get("/api/export/excel")
def export_excel(
    branch: Optional[str] = None,
    risk_level: Optional[str] = None,
):
    ensure_db_ready()
    records = list_predictions(branch=branch, risk_level=risk_level)
    xlsx_bytes = build_excel_report(records)
    return StreamingResponse(
        io.BytesIO(xlsx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=student_performance_report.xlsx"},
    )


@app.get("/api/export/csv")
def export_csv(
    branch: Optional[str] = None,
    risk_level: Optional[str] = None,
):
    ensure_db_ready()
    records = list_predictions(branch=branch, risk_level=risk_level)
    output = io.StringIO()
    if records:
        writer = csv.DictWriter(output, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)
    else:
        output.write("roll_no,name,branch,semester,predicted_score,predicted_grade,risk_level\n")
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=student_performance_report.csv"},
    )


@app.get("/api/sample-csv")
def download_sample_csv():
    sample_path = DATA_DIR / "sample_batch.csv"
    if not sample_path.exists():
        raise HTTPException(status_code=404, detail="Sample batch CSV not found.")
    return FileResponse(
        path=str(sample_path),
        media_type="text/csv",
        filename="sample_batch.csv",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
