"""
Train and benchmark Machine Learning models for the Student Performance Prediction System.
Saves trained regression & classification artifacts and evaluation metrics.
"""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from ml.generate_dataset import generate_sample_batch, generate_students_dataset

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ML_DIR = BASE_DIR / "ml"

FEATURE_COLS = [
    "attendance_pct",
    "study_hours",
    "previous_cgpa",
    "internal_marks",
    "assignment_score",
    "lab_score",
    "backlogs",
    "extracurricular",
]

FEATURE_LABELS = {
    "attendance_pct": "Attendance (%)",
    "study_hours": "Weekly Study Hours",
    "previous_cgpa": "Previous CGPA",
    "internal_marks": "Internal Marks (/30)",
    "assignment_score": "Assignment Score (/20)",
    "lab_score": "Lab Performance (/20)",
    "backlogs": "Active Backlogs",
    "extracurricular": "Extracurricular Activity",
}

RISK_CLASSES = ["At-Risk", "Average", "High Performer"]


def train_and_evaluate() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ML_DIR.mkdir(parents=True, exist_ok=True)

    dataset_path = DATA_DIR / "students_dataset.csv"
    if not dataset_path.exists():
        df = generate_students_dataset()
        df.to_csv(dataset_path, index=False)
    else:
        df = pd.read_csv(dataset_path)

    batch_path = DATA_DIR / "sample_batch.csv"
    if not batch_path.exists():
        generate_sample_batch().to_csv(batch_path, index=False)

    X = df[FEATURE_COLS]
    y_score = df["final_score"]
    y_risk = df["risk_level"]

    X_train, X_test, y_score_train, y_score_test, y_risk_train, y_risk_test = train_test_split(
        X, y_score, y_risk, test_size=0.20, random_state=42, stratify=y_risk
    )

    classifiers = {
        "Logistic Regression": Pipeline(
            [("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=42))]
        ),
        "Decision Tree": DecisionTreeClassifier(max_depth=6, min_samples_leaf=4, random_state=42),
        "Support Vector Machine": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", CalibratedClassifierCV(SVC(kernel="rbf", C=2.0, random_state=42), cv=3)),
            ]
        ),
        "Random Forest": RandomForestClassifier(n_estimators=200, max_depth=10, min_samples_leaf=2, random_state=42),
        "Gradient Boosting": GradientBoostingClassifier(n_estimators=150, learning_rate=0.08, max_depth=3, random_state=42),
    }

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    clf_results = []
    trained_classifiers = {}

    for name, model in classifiers.items():
        t0 = time.perf_counter()
        model.fit(X_train, y_risk_train)
        train_time_ms = (time.perf_counter() - t0) * 1000.0

        t1 = time.perf_counter()
        y_pred = model.predict(X_test)
        infer_ms_per_student = ((time.perf_counter() - t1) * 1000.0) / len(X_test)

        cv_scores = cross_val_score(model, X, y_risk, cv=skf, scoring="accuracy")
        acc = accuracy_score(y_risk_test, y_pred)
        prec = precision_score(y_risk_test, y_pred, average="weighted", zero_division=0)
        rec = recall_score(y_risk_test, y_pred, average="weighted", zero_division=0)
        f1 = f1_score(y_risk_test, y_pred, average="weighted", zero_division=0)

        clf_results.append(
            {
                "model": name,
                "accuracy_pct": round(acc * 100, 2),
                "cv_accuracy_pct": round(float(np.mean(cv_scores)) * 100, 2),
                "precision_pct": round(prec * 100, 2),
                "recall_pct": round(rec * 100, 2),
                "f1_pct": round(f1 * 100, 2),
                "train_time_ms": round(train_time_ms, 2),
                "infer_ms_per_student": round(infer_ms_per_student, 4),
            }
        )
        trained_classifiers[name] = model

    best_clf_entry = max(clf_results, key=lambda x: (x["accuracy_pct"], x["f1_pct"]))
    best_clf_name = best_clf_entry["model"]
    best_clf = trained_classifiers[best_clf_name]

    # Train and evaluate regression models for final percentage prediction
    regressors = {
        "Ridge Regression": Pipeline([("scaler", StandardScaler()), ("reg", Ridge(alpha=1.0))]),
        "Random Forest Regressor": RandomForestRegressor(n_estimators=200, max_depth=12, random_state=42),
        "Gradient Boosting Regressor": GradientBoostingRegressor(
            n_estimators=180, learning_rate=0.06, max_depth=3, random_state=42
        ),
    }

    reg_results = []
    trained_regressors = {}
    for name, reg in regressors.items():
        reg.fit(X_train, y_score_train)
        preds = reg.predict(X_test)
        reg_results.append(
            {
                "model": name,
                "mae": round(float(mean_absolute_error(y_score_test, preds)), 2),
                "rmse": round(float(root_mean_squared_error(y_score_test, preds)), 2),
                "r2": round(float(r2_score(y_score_test, preds)), 4),
            }
        )
        trained_regressors[name] = reg

    best_reg_entry = max(reg_results, key=lambda x: x["r2"])
    best_reg_name = best_reg_entry["model"]
    best_reg = trained_regressors[best_reg_name]

    # Feature importance from Random Forest / Gradient Boosting Regressor
    rf_for_importance = trained_regressors.get("Random Forest Regressor", best_reg)
    importances = getattr(rf_for_importance, "feature_importances_", None)
    if importances is None:
        importances = np.ones(len(FEATURE_COLS)) / len(FEATURE_COLS)
    feature_importance = sorted(
        [
            {
                "feature": col,
                "label": FEATURE_LABELS[col],
                "importance_pct": round(float(imp) * 100, 2),
            }
            for col, imp in zip(FEATURE_COLS, importances)
        ],
        key=lambda x: x["importance_pct"],
        reverse=True,
    )

    # Confusion matrix for best classifier
    y_risk_pred = best_clf.predict(X_test)
    cm = confusion_matrix(y_risk_test, y_risk_pred, labels=RISK_CLASSES).tolist()

    # Condition-wise evaluation on held-out test set (mirrors Table V in Sample Report)
    test_df = X_test.copy()
    test_df["actual_risk"] = y_risk_test.values
    test_df["pred_risk"] = y_risk_pred
    test_df["actual_score"] = y_score_test.values
    test_df["pred_score"] = best_reg.predict(X_test)

    # Also test a partial-history simulation (prior CGPA imputed with class mean 7.1)
    X_first_sem = X_test.copy()
    X_first_sem["previous_cgpa"] = 7.10
    first_sem_pred = best_clf.predict(X_first_sem)

    conditions = [
        ("Complete Academic Profile", test_df["actual_risk"] == test_df["pred_risk"]),
        (
            "High Attendance (>= 75%)",
            (test_df["actual_risk"] == test_df["pred_risk"])[test_df["attendance_pct"] >= 75.0],
        ),
        (
            "At-Risk / Low Attendance (< 75%)",
            (test_df["actual_risk"] == test_df["pred_risk"])[test_df["attendance_pct"] < 75.0],
        ),
        (
            "Students with Active Backlogs (> 0)",
            (test_df["actual_risk"] == test_df["pred_risk"])[test_df["backlogs"] > 0],
        ),
        (
            "Mid-Sem / Imputed Prior CGPA",
            pd.Series(y_risk_test.values == first_sem_pred),
        ),
    ]

    condition_results = []
    for cond_name, mask_series in conditions:
        total = int(len(mask_series))
        correct = int(mask_series.sum())
        acc_pct = round((correct / total) * 100, 1) if total > 0 else 0.0
        condition_results.append(
            {
                "condition": cond_name,
                "samples": total,
                "correct": correct,
                "accuracy_pct": acc_pct,
            }
        )

    # Benchmark 60-student class batch prediction latency
    sample_60 = X_test.iloc[:60] if len(X_test) >= 60 else X.iloc[:60]
    tb = time.perf_counter()
    _ = best_reg.predict(sample_60)
    _ = best_clf.predict_proba(sample_60)
    batch_60_ms = round((time.perf_counter() - tb) * 1000.0, 2)

    artifacts = {
        "classifier": best_clf,
        "regressor": best_reg,
        "classifier_name": best_clf_name,
        "regressor_name": best_reg_name,
        "feature_cols": FEATURE_COLS,
        "risk_classes": RISK_CLASSES,
        "feature_means": X_train.mean().to_dict(),
    }
    joblib.dump(artifacts, ML_DIR / "model_artifacts.joblib")

    metrics = {
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "feature_count": len(FEATURE_COLS),
        "best_classifier": best_clf_entry,
        "best_regressor": best_reg_entry,
        "classifier_comparison": clf_results,
        "regressor_comparison": reg_results,
        "feature_importance": feature_importance,
        "confusion_matrix": {"labels": RISK_CLASSES, "matrix": cm},
        "condition_results": condition_results,
        "batch_60_latency_ms": batch_60_ms,
        "risk_distribution": df["risk_level"].value_counts().to_dict(),
    }

    with open(ML_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


if __name__ == "__main__":
    summary = train_and_evaluate()
    print(f"Best Classifier: {summary['best_classifier']['model']} ({summary['best_classifier']['accuracy_pct']}% acc)")
    print(f"Best Regressor:  {summary['best_regressor']['model']} (R2={summary['best_regressor']['r2']}, MAE={summary['best_regressor']['mae']})")
    print("Condition Results:", summary["condition_results"])
