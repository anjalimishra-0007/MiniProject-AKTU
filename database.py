"""
SQLite 3 database layer and Excel/CSV export utilities for the
Student Performance Prediction System.
"""

import io
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "student_performance.db"


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                roll_no TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                branch TEXT NOT NULL DEFAULT 'CSE',
                semester INTEGER NOT NULL DEFAULT 7,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                roll_no TEXT NOT NULL,
                attendance_pct REAL NOT NULL,
                study_hours REAL NOT NULL,
                previous_cgpa REAL NOT NULL,
                internal_marks REAL NOT NULL,
                assignment_score REAL NOT NULL,
                lab_score REAL NOT NULL,
                backlogs INTEGER NOT NULL,
                extracurricular INTEGER NOT NULL,
                predicted_score REAL NOT NULL,
                predicted_grade TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                confidence REAL NOT NULL,
                recommendations TEXT NOT NULL,
                predicted_at TEXT NOT NULL,
                FOREIGN KEY (roll_no) REFERENCES students(roll_no) ON DELETE CASCADE
            );
            """
        )
        conn.commit()


def seed_initial_records(predictor: Any, db_path: Path = DB_PATH) -> None:
    """Populate initial realistic records on first launch if database is empty."""
    with get_connection(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
        if count > 0:
            return

    sample_path = DATA_DIR / "sample_batch.csv"
    if not sample_path.exists():
        return

    df_sample = pd.read_csv(sample_path).head(8)
    predictions = predictor.predict_batch(df_sample)
    for item in predictions:
        save_student_prediction(item, db_path=db_path)


def save_student_prediction(record: dict[str, Any], db_path: Path = DB_PATH) -> int:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    recs = record.get("recommendations", "")
    if isinstance(recs, list):
        recs = " | ".join(recs)

    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO students (roll_no, name, branch, semester, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(roll_no) DO UPDATE SET
                name = excluded.name,
                branch = excluded.branch,
                semester = excluded.semester;
            """,
            (
                str(record["roll_no"]).strip(),
                str(record["name"]).strip(),
                str(record.get("branch", "CSE")).strip(),
                int(record.get("semester", 7)),
                now_str,
            ),
        )
        cursor = conn.execute(
            """
            INSERT INTO predictions (
                roll_no, attendance_pct, study_hours, previous_cgpa,
                internal_marks, assignment_score, lab_score, backlogs,
                extracurricular, predicted_score, predicted_grade,
                risk_level, confidence, recommendations, predicted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                str(record["roll_no"]).strip(),
                float(record["attendance_pct"]),
                float(record["study_hours"]),
                float(record["previous_cgpa"]),
                float(record["internal_marks"]),
                float(record["assignment_score"]),
                float(record["lab_score"]),
                int(record["backlogs"]),
                int(record["extracurricular"]),
                float(record["predicted_score"]),
                str(record["predicted_grade"]),
                str(record["risk_level"]),
                float(record["confidence"]),
                recs,
                now_str,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_predictions(
    search: Optional[str] = None,
    branch: Optional[str] = None,
    risk_level: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    query = """
        SELECT
            p.id,
            s.roll_no,
            s.name,
            s.branch,
            s.semester,
            p.attendance_pct,
            p.study_hours,
            p.previous_cgpa,
            p.internal_marks,
            p.assignment_score,
            p.lab_score,
            p.backlogs,
            p.extracurricular,
            p.predicted_score,
            p.predicted_grade,
            p.risk_level,
            p.confidence,
            p.recommendations,
            p.predicted_at
        FROM predictions p
        JOIN students s ON p.roll_no = s.roll_no
        WHERE 1=1
    """
    params: list[Any] = []
    if search:
        like = f"%{search.strip()}%"
        query += " AND (s.name LIKE ? OR s.roll_no LIKE ?)"
        params.extend([like, like])
    if branch and branch != "All":
        query += " AND s.branch = ?"
        params.append(branch)
    if risk_level and risk_level != "All":
        query += " AND p.risk_level = ?"
        params.append(risk_level)

    query += " ORDER BY p.id DESC;"

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def delete_prediction(prediction_id: int, db_path: Path = DB_PATH) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM predictions WHERE id = ?;", (prediction_id,))
        conn.commit()
        return cur.rowcount > 0


def get_dashboard_summary(db_path: Path = DB_PATH) -> dict[str, Any]:
    with get_connection(db_path) as conn:
        total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        total_predictions = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
        avg_row = conn.execute("SELECT AVG(predicted_score), AVG(attendance_pct) FROM predictions").fetchone()
        avg_score = round(float(avg_row[0]), 2) if avg_row[0] is not None else 0.0
        avg_attendance = round(float(avg_row[1]), 1) if avg_row[1] is not None else 0.0

        risk_rows = conn.execute(
            "SELECT risk_level, COUNT(*) as cnt FROM predictions GROUP BY risk_level"
        ).fetchall()
        risk_counts = {"High Performer": 0, "Average": 0, "At-Risk": 0}
        for r in risk_rows:
            risk_counts[r["risk_level"]] = int(r["cnt"])

        return {
            "total_students": int(total_students),
            "total_predictions": int(total_predictions),
            "average_predicted_score": avg_score,
            "average_attendance_pct": avg_attendance,
            "risk_counts": risk_counts,
        }


def build_excel_report(records: list[dict[str, Any]]) -> bytes:
    """Create a formatted Excel (.xlsx) report buffer from prediction records."""
    columns = [
        "roll_no",
        "name",
        "branch",
        "semester",
        "attendance_pct",
        "study_hours",
        "previous_cgpa",
        "internal_marks",
        "assignment_score",
        "lab_score",
        "backlogs",
        "predicted_score",
        "predicted_grade",
        "risk_level",
        "confidence",
        "predicted_at",
    ]
    df = pd.DataFrame(records)
    if df.empty:
        df = pd.DataFrame(columns=columns)
    else:
        available = [c for c in columns if c in df.columns]
        df = df[available]

    rename_map = {
        "roll_no": "Roll No.",
        "name": "Student Name",
        "branch": "Branch",
        "semester": "Semester",
        "attendance_pct": "Attendance (%)",
        "study_hours": "Study Hrs/Wk",
        "previous_cgpa": "Prev CGPA",
        "internal_marks": "Internal (/30)",
        "assignment_score": "Assignment (/20)",
        "lab_score": "Lab (/20)",
        "backlogs": "Backlogs",
        "predicted_score": "Predicted Score (%)",
        "predicted_grade": "Grade",
        "risk_level": "Risk Level",
        "confidence": "Confidence (%)",
        "predicted_at": "Timestamp",
    }
    df = df.rename(columns=rename_map)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name="Predictions")
        workbook = writer.book
        worksheet = writer.sheets["Predictions"]

        header_fmt = workbook.add_format(
            {"bold": True, "bg_color": "#0F3D4C", "font_color": "#FFFFFF", "border": 1}
        )
        for col_idx, col_name in enumerate(df.columns):
            worksheet.write(0, col_idx, col_name, header_fmt)
            max_len = max([len(str(col_name))] + [len(str(v)) for v in df[col_name].tolist()]) if not df.empty else len(str(col_name))
            worksheet.set_column(col_idx, col_idx, min(max_len + 4, 28))

    output.seek(0)
    return output.read()
