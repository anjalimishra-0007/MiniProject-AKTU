# Student Performance Prediction System

**Live Demo:** [https://mini-project-aktu.vercel.app/](https://mini-project-aktu.vercel.app/)

A full-stack Machine Learning web application for forecasting student end-semester percentages, expected letter grades, and academic risk status (`High Performer`, `Average`, `At-Risk`), built for B.Tech Mini Project assessment (HIET Ghaziabad / AKTU).

## Features
- **Single-Student Prediction**: Interactive form with sample presets (`Topper`, `Average`, `At-Risk`), live SVG score gauge, AKTU grade mapping (`O` to `F`), class probability breakdown, feature impact analysis, and personalized study recommendations.
- **Batch Class CSV Prediction**: Upload a CSV for an entire class (sample available at `data/sample_batch.csv`) to evaluate all students in milliseconds.
- **SQLite 3 Persistence**: Relational `students` and `predictions` tables (`data/student_performance.db`) with search, branch/risk filtering, and record deletion.
- **Excel & CSV Report Export**: Download formatted `.xlsx` spreadsheets and `.csv` reports directly from the dashboard.
- **Model Analytics Dashboard**: Live benchmark comparison across 5 classifiers and 3 regressors, feature importance ranking, condition-wise accuracy, and confusion matrix.

## Project Structure
```
MiniProject-WEB/
├── app.py                     # FastAPI server & REST endpoints
├── database.py                # SQLite 3 schema, CRUD & Excel/CSV export
├── requirements.txt
├── data/
│   ├── students_dataset.csv   # 600-record benchmark dataset
│   ├── sample_batch.csv       # 15-student sample CSV for batch upload
│   └── student_performance.db # SQLite database (auto-created on startup)
├── ml/
│   ├── generate_dataset.py    # Dataset generator
│   ├── train_model.py         # Model benchmarking & artifact training
│   ├── predictor.py           # Runtime inference & recommendation engine
│   ├── metrics.json           # Evaluation benchmarks
│   └── model_artifacts.joblib # Saved Gradient Boosting models
├── static/                    # CSS & interactive JS frontend
├── templates/index.html       # 4-tab web dashboard
├── tests/test_app.py          # Automated pytest suite
└── docs/
    ├── team_config.json       # Edit student names, roll nos, branch & guide here
    ├── generate_assets.py     # Diagrams & evaluation charts generator
    ├── generate_report.py     # Builds Mini_Project_Report.pdf & .docx
    ├── generate_ppt.py        # Builds Student_Performance_Prediction_PPT.pptx
    ├── Mini_Project_Report.pdf
    ├── Mini_Project_Report.docx
    └── Student_Performance_Prediction_PPT.pptx
```

## Quick Start

1. **Install dependencies** (if not already installed):
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Web Application**:
   ```bash
   python3 app.py
   ```
   Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

3. **Run Tests**:
   ```bash
   pytest -v tests/test_app.py
   ```

4. **Customize Team Details & Regenerate Report / PPT**:
   Update `docs/team_config.json` with your student names, roll numbers, branch (`CSE`, `AIML`, or `IT`), guide name, and date, then run:
   ```bash
   python3 docs/generate_report.py
   python3 docs/generate_ppt.py
   ```
