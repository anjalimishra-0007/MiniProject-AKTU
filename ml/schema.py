"""
Shared feature definitions and AKTU grading/risk helpers with zero heavy dependencies.
"""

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


def score_to_grade(score: float) -> str:
    if score >= 90:
        return "O"
    if score >= 80:
        return "A+"
    if score >= 70:
        return "A"
    if score >= 60:
        return "B+"
    if score >= 50:
        return "B"
    if score >= 40:
        return "C"
    return "F"


def score_to_risk(score: float) -> str:
    if score >= 75:
        return "High Performer"
    if score >= 50:
        return "Average"
    return "At-Risk"
