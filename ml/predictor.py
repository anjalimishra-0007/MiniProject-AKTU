"""
Runtime inference engine for the Student Performance Prediction System.
Loads trained scikit-learn artifacts, produces score/grade/risk predictions,
feature impact breakdown, and personalized academic recommendations.
"""

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.generate_dataset import score_to_grade, score_to_risk
from ml.train_model import FEATURE_COLS, FEATURE_LABELS, train_and_evaluate

ML_DIR = Path(__file__).resolve().parent
ARTIFACTS_PATH = ML_DIR / "model_artifacts.joblib"
METRICS_PATH = ML_DIR / "metrics.json"


class StudentPerformancePredictor:
    def __init__(self) -> None:
        if not ARTIFACTS_PATH.exists() or not METRICS_PATH.exists():
            train_and_evaluate()
        self.artifacts = joblib.load(ARTIFACTS_PATH)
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
        df = pd.DataFrame([row], columns=self.feature_cols)

        raw_score = float(self.regressor.predict(df)[0])
        predicted_score = round(float(np.clip(raw_score, 0.0, 100.0)), 2)
        predicted_grade = score_to_grade(predicted_score)

        probs = self.classifier.predict_proba(df)[0]
        classes = list(self.classifier.classes_)
        prob_map = {cls: round(float(p) * 100.0, 2) for cls, p in zip(classes, probs)}

        clf_risk = str(self.classifier.predict(df)[0])
        # Keep risk label aligned with predicted score if score sits clearly in boundary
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

    def predict_batch(self, df_input: pd.DataFrame) -> list[dict[str, Any]]:
        results = []
        for _, row in df_input.iterrows():
            features = {col: float(row[col]) for col in self.feature_cols}
            pred = self.predict_one(features)
            results.append(
                {
                    "roll_no": str(row.get("roll_no", "")).strip(),
                    "name": str(row.get("name", "Student")).strip(),
                    "branch": str(row.get("branch", "CSE")).strip(),
                    "semester": int(row.get("semester", 7)),
                    **features,
                    "predicted_score": pred["predicted_score"],
                    "predicted_grade": pred["predicted_grade"],
                    "risk_level": pred["risk_level"],
                    "confidence": pred["confidence"],
                    "recommendations": " | ".join(pred["recommendations"]),
                }
            )
        return results
