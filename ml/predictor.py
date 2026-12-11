"""
Runtime inference engine for the Student Performance Prediction System.
Uses lightweight NumPy + Joblib + Scikit-learn without Pandas at runtime
so serverless deployments (such as Vercel) stay fast and compact.
"""

import csv
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor

from ml.schema import FEATURE_COLS, FEATURE_LABELS, RISK_CLASSES, score_to_grade, score_to_risk

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ML_DIR = Path(__file__).resolve().parent
ARTIFACTS_PATH = ML_DIR / "model_artifacts.joblib"
METRICS_PATH = ML_DIR / "metrics.json"


def _train_fallback_artifacts() -> dict[str, Any]:
    """Train models directly from CSV without pandas if serialized joblib fails to load."""
    dataset_path = DATA_DIR / "students_dataset.csv"
    rows: list[list[float]] = []
    y_score: list[float] = []
    y_risk: list[str] = []

    with open(dataset_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append([float(r[col]) for col in FEATURE_COLS])
            y_score.append(float(r["final_score"]))
            y_risk.append(str(r["risk_level"]))

    X = np.array(rows, dtype=float)
    clf = GradientBoostingClassifier(n_estimators=150, learning_rate=0.08, max_depth=3, random_state=42)
    reg = GradientBoostingRegressor(n_estimators=180, learning_rate=0.06, max_depth=3, random_state=42)
    clf.fit(X, np.array(y_risk))
    reg.fit(X, np.array(y_score, dtype=float))

    means = {col: float(np.mean(X[:, i])) for i, col in enumerate(FEATURE_COLS)}
    return {
        "classifier": clf,
        "regressor": reg,
        "classifier_name": "Gradient Boosting",
        "regressor_name": "Gradient Boosting Regressor",
        "feature_cols": FEATURE_COLS,
        "risk_classes": RISK_CLASSES,
        "feature_means": means,
    }


class StudentPerformancePredictor:
    def __init__(self) -> None:
        if ARTIFACTS_PATH.exists():
            try:
                self.artifacts = joblib.load(ARTIFACTS_PATH)
            except Exception:
                self.artifacts = _train_fallback_artifacts()
        else:
            self.artifacts = _train_fallback_artifacts()

        self.classifier = self.artifacts["classifier"]
        self.regressor = self.artifacts["regressor"]
        self.feature_cols = self.artifacts["feature_cols"]
        self.feature_means = self.artifacts["feature_means"]

    def get_metrics(self) -> dict[str, Any]:
        with open(METRICS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)

    def _build_recommendations(self, features: dict[str, float], predicted_score: float) -> list[str]:
        tips: list[str] = []
        if features["attendance_pct"] < 75.0:
            tips.append(
                f"Attendance is {features['attendance_pct']:.1f}% (below the 75% AKTU threshold). "
                "Raising attendance above 80% can recover 4-6% in final assessment."
            )
        if features["study_hours"] < 14.0:
            tips.append(
                f"Weekly self-study is {features['study_hours']:.1f} hrs. "
                "Increasing focused study to 16-20 hrs/week is strongly correlated with Grade A or higher."
            )
        if features["internal_marks"] < 18.0:
            tips.append(
                f"Internal assessment ({features['internal_marks']:.1f}/30) needs improvement; "
                "prioritize sessional test revision and faculty doubt-clearing sessions."
            )
        if features["assignment_score"] < 12.0:
            tips.append(
                "Submit pending assignments and weekly tutorials on time to strengthen internal weightage."
            )
        if features["lab_score"] < 13.0:
            tips.append(
                "Lab score is below average; complete practical files and viva preparation early."
            )
        if features["backlogs"] > 0:
            tips.append(
                f"Clear the {int(features['backlogs'])} active backlog(s) via remedial classes to prevent carry-over stress."
            )
        if features["extracurricular"] == 0 and predicted_score >= 65.0:
            tips.append(
                "Consider joining technical workshops or mini-hackathons to strengthen practical problem-solving."
            )
        if not tips:
            tips.append(
                "Strong academic profile across attendance, internals, and study consistency. "
                "Maintain momentum and target research or competitive project work."
            )
        return tips

    def _compute_factor_contributions(self, features: dict[str, float]) -> list[dict[str, Any]]:
        """Normalized directional impact comparing student metrics against dataset averages."""
        weights = {
            "attendance_pct": 0.22,
            "previous_cgpa": 0.20,
            "internal_marks": 0.22,
            "study_hours": 0.14,
            "assignment_score": 0.09,
            "lab_score": 0.07,
            "backlogs": -0.25,
            "extracurricular": 0.05,
        }
        ranges = {
            "attendance_pct": 30.0,
            "previous_cgpa": 3.0,
            "internal_marks": 12.0,
            "study_hours": 18.0,
            "assignment_score": 8.0,
            "lab_score": 8.0,
            "backlogs": 2.0,
            "extracurricular": 1.0,
        }
        items = []
        for col in self.feature_cols:
            val = float(features[col])
            mean_val = float(self.feature_means.get(col, val))
            delta = (val - mean_val) / ranges[col]
            impact = round(delta * weights[col] * 100.0, 2)
            items.append(
                {
                    "feature": col,
                    "label": FEATURE_LABELS[col],
                    "value": val,
                    "benchmark": round(mean_val, 2),
                    "impact": impact,
                }
            )
        items.sort(key=lambda x: abs(x["impact"]), reverse=True)
        return items

    def predict_one(self, payload: dict[str, Any]) -> dict[str, Any]:
        row = {col: float(payload[col]) for col in self.feature_cols}
        X = np.array([[row[col] for col in self.feature_cols]], dtype=float)

        raw_score = float(self.regressor.predict(X)[0])
        predicted_score = round(float(np.clip(raw_score, 0.0, 100.0)), 2)
        predicted_grade = score_to_grade(predicted_score)

        probs = self.classifier.predict_proba(X)[0]
        classes = list(self.classifier.classes_)
        prob_map = {cls: round(float(p) * 100.0, 2) for cls, p in zip(classes, probs)}

        clf_risk = str(self.classifier.predict(X)[0])
        score_risk = score_to_risk(predicted_score)
        risk_level = clf_risk if abs(predicted_score - 50.0) < 2.5 or abs(predicted_score - 75.0) < 2.5 else score_risk
        confidence = round(float(prob_map.get(risk_level, max(probs) * 100.0)), 2)

        recommendations = self._build_recommendations(row, predicted_score)
        factors = self._compute_factor_contributions(row)

        return {
            "predicted_score": predicted_score,
            "predicted_grade": predicted_grade,
            "risk_level": risk_level,
            "confidence": confidence,
            "class_probabilities": prob_map,
            "recommendations": recommendations,
            "factor_contributions": factors,
        }

    def predict_batch(self, rows_input: list[dict[str, Any]]) -> list[dict[str, Any]]:
        results = []
        for row in rows_input:
            features = {col: float(row[col]) for col in self.feature_cols}
            pred = self.predict_one(features)
            results.append(
                {
                    "roll_no": str(row.get("roll_no", "")).strip(),
                    "name": str(row.get("name", "Student")).strip(),
                    "branch": str(row.get("branch", "CSE")).strip(),
                    "semester": int(float(row.get("semester", 7))),
                    **features,
                    "predicted_score": pred["predicted_score"],
                    "predicted_grade": pred["predicted_grade"],
                    "risk_level": pred["risk_level"],
                    "confidence": pred["confidence"],
                    "recommendations": " | ".join(pred["recommendations"]),
                }
            )
        return results
