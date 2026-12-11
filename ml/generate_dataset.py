"""
Generate a realistic 600-student engineering academic dataset and a sample batch CSV
for the Student Performance Prediction System.
"""

from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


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


def generate_students_dataset(n_samples: int = 600, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    # Latent academic engagement factor creates realistic feature correlations
    engagement = rng.normal(loc=0.25, scale=1.05, size=n_samples)

    attendance_pct = np.clip(76.0 + 11.5 * engagement + rng.normal(0, 6.0, n_samples), 40.0, 100.0)
    study_hours = np.clip(16.0 + 6.5 * engagement + rng.normal(0, 3.8, n_samples), 2.0, 42.0)
    previous_cgpa = np.clip(7.1 + 1.05 * engagement + rng.normal(0, 0.55, n_samples), 4.0, 9.95)
    internal_marks = np.clip(19.5 + 4.4 * engagement + rng.normal(0, 2.2, n_samples), 4.0, 30.0)
    assignment_score = np.clip(13.5 + 2.8 * engagement + rng.normal(0, 1.8, n_samples), 2.0, 20.0)
    lab_score = np.clip(14.2 + 2.5 * engagement + rng.normal(0, 1.8, n_samples), 4.0, 20.0)

    # Backlogs are higher when engagement and attendance are low
    backlog_lambda = np.clip(1.0 - 0.85 * engagement, 0.04, 3.0)
    backlogs = np.clip(rng.poisson(lam=backlog_lambda), 0, 5)

    extracurricular_prob = 1.0 / (1.0 + np.exp(-(0.6 * engagement - 0.1)))
    extracurricular = rng.binomial(1, extracurricular_prob)

    # Non-linear ground-truth score formula with diminishing returns & threshold effects
    attendance_penalty = np.where(attendance_pct < 70.0, (70.0 - attendance_pct) * 0.48, 0.0)
    backlog_penalty = backlogs * 3.4 + np.where(backlogs >= 2, 3.2, 0.0)
    synergy_bonus = 3.0 * ((attendance_pct >= 82.0) & (study_hours >= 18.0) & (internal_marks >= 22.0)).astype(float)

    raw_score = (
        0.19 * attendance_pct
        + 0.45 * np.sqrt(study_hours) * 2.2
        + 2.95 * previous_cgpa
        + 0.74 * internal_marks
        + 0.54 * assignment_score
        + 0.48 * lab_score
        + 1.8 * extracurricular
        + synergy_bonus
        - attendance_penalty
        - backlog_penalty
        - 8.2
        + rng.normal(0, 1.9, n_samples)
    )

    final_score = np.round(np.clip(raw_score, 18.0, 98.5), 2)

    df = pd.DataFrame(
        {
            "roll_no": [f"230068010{i+1:04d}" for i in range(n_samples)],
            "attendance_pct": np.round(attendance_pct, 1),
            "study_hours": np.round(study_hours, 1),
            "previous_cgpa": np.round(previous_cgpa, 2),
            "internal_marks": np.round(internal_marks, 1),
            "assignment_score": np.round(assignment_score, 1),
            "lab_score": np.round(lab_score, 1),
            "backlogs": backlogs.astype(int),
            "extracurricular": extracurricular.astype(int),
            "final_score": final_score,
        }
    )

    df["grade"] = df["final_score"].apply(score_to_grade)
    df["risk_level"] = df["final_score"].apply(score_to_risk)
    return df


def generate_sample_batch(seed: int = 99) -> pd.DataFrame:
    """Create a realistic 15-student CSV ready for batch upload testing."""
    names = [
        "Aarav Sharma",
        "Ananya Verma",
        "Rohan Gupta",
        "Priya Singh",
        "Karan Malhotra",
        "Sneha Mishra",
        "Vikram Yadav",
        "Neha Tiwari",
        "Aditya Raj",
        "Pooja Chauhan",
        "Siddharth Joshi",
        "Ishita Agarwal",
        "Manish Kumar",
        "Riya Saxena",
        "Devansh Patel",
    ]
    branches = ["CSE", "CSE (AIML)", "IT"]
    rng = np.random.default_rng(seed)

    rows = []
    for idx, name in enumerate(names):
        tier = idx % 3  # mix of high performers, average, and at-risk students
        if tier == 0:
            att, hrs, cgpa, internal, assign, lab, bl, extra = (
                rng.uniform(84, 97),
                rng.uniform(22, 34),
                rng.uniform(8.0, 9.4),
                rng.uniform(23, 29),
                rng.uniform(16, 20),
                rng.uniform(16, 20),
                0,
                1,
            )
        elif tier == 1:
            att, hrs, cgpa, internal, assign, lab, bl, extra = (
                rng.uniform(68, 82),
                rng.uniform(12, 20),
                rng.uniform(6.4, 7.8),
                rng.uniform(16, 23),
                rng.uniform(11, 16),
                rng.uniform(12, 16),
                int(rng.choice([0, 1])),
                int(rng.choice([0, 1])),
            )
        else:
            att, hrs, cgpa, internal, assign, lab, bl, extra = (
                rng.uniform(44, 62),
                rng.uniform(4, 10),
                rng.uniform(4.5, 6.0),
                rng.uniform(7, 14),
                rng.uniform(5, 10),
                rng.uniform(6, 11),
                int(rng.integers(1, 4)),
                0,
            )
        rows.append(
            {
                "roll_no": f"2300681530{idx+1:03d}",
                "name": name,
                "branch": branches[idx % len(branches)],
                "semester": 7,
                "attendance_pct": round(float(att), 1),
                "study_hours": round(float(hrs), 1),
                "previous_cgpa": round(float(cgpa), 2),
                "internal_marks": round(float(internal), 1),
                "assignment_score": round(float(assign), 1),
                "lab_score": round(float(lab), 1),
                "backlogs": bl,
                "extracurricular": extra,
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dataset = generate_students_dataset()
    dataset_path = DATA_DIR / "students_dataset.csv"
    dataset.to_csv(dataset_path, index=False)

    batch_df = generate_sample_batch()
    batch_path = DATA_DIR / "sample_batch.csv"
    batch_df.to_csv(batch_path, index=False)

    print(f"Generated {len(dataset)} records at {dataset_path}")
    print("Risk distribution:\n", dataset["risk_level"].value_counts().to_dict())
    print(f"Generated {len(batch_df)} sample batch records at {batch_path}")
