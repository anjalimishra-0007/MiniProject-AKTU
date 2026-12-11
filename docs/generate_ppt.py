"""
Generate the Viva Presentation PowerPoint (.pptx) for the
Student Performance Prediction System using python-pptx.
"""

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = Path(__file__).resolve().parent
ASSETS_DIR = DOCS_DIR / "assets"
METRICS_PATH = BASE_DIR / "ml" / "metrics.json"
TEAM_CONFIG_PATH = DOCS_DIR / "team_config.json"

TEAL_DARK = RGBColor(11, 53, 66)
TEAL_MID = RGBColor(31, 122, 140)
DARK_TEXT = RGBColor(22, 36, 45)
MUTED_TEXT = RGBColor(91, 109, 122)
WHITE = RGBColor(255, 255, 255)
LIGHT_BG = RGBColor(244, 247, 249)


def add_header(slide, title: str, subtitle: str = "") -> None:
    # Top accent bar
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL_DARK
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.14), Inches(11.8), Inches(0.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = WHITE

    if subtitle:
        p2 = tf.add_paragraph()
        p2.text = subtitle
        p2.font.size = Pt(13)
        p2.font.color.rgb = RGBColor(208, 228, 234)


def add_footer(slide, page_num: int, total: int) -> None:
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(7.05), Inches(12.1), Inches(0.32))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = f"Student Performance Prediction System  |  HIET Ghaziabad  |  Slide {page_num} of {total}"
    p.font.size = Pt(10.5)
    p.font.color.rgb = MUTED_TEXT
    p.alignment = PP_ALIGN.RIGHT


def add_bullets(slide, left, top, width, height, items: list[str], font_size: int = 17, title: str = "") -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    if title:
        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(font_size + 2)
        p.font.bold = True
        p.font.color.rgb = TEAL_DARK
        p.space_after = Pt(8)
        first = False
    for text in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = f"•  {text}"
        p.font.size = Pt(font_size)
        p.font.color.rgb = DARK_TEXT
        p.space_after = Pt(10)


def add_table(slide, left, top, width, height, headers: list[str], rows: list[list[str]], font_size: int = 12):
    tbl_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = TEAL_DARK
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.size = Pt(font_size)
        p.font.bold = True
        p.font.color.rgb = WHITE
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if i % 2 == 1 else LIGHT_BG
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.font.size = Pt(font_size)
            p.font.color.rgb = DARK_TEXT


def build_ppt() -> Path:
    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    with open(TEAM_CONFIG_PATH, "r", encoding="utf-8") as f:
        team = json.load(f)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total_slides = 12

    # Slide 1: Title Slide
    s1 = prs.slides.add_slide(blank)
    bg = s1.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = TEAL_DARK
    bg.line.fill.background()

    logo_path = ASSETS_DIR / "hiet_logo.png"
    if logo_path.exists():
        s1.shapes.add_picture(str(logo_path), Inches(10.7), Inches(0.65), width=Inches(1.8))

    tb1 = s1.shapes.add_textbox(Inches(0.85), Inches(0.9), Inches(9.5), Inches(2.5))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    p.text = "MINI PROJECT VIVA PRESENTATION"
    p.font.size = Pt(15)
    p.font.bold = True
    p.font.color.rgb = RGBColor(162, 214, 226)
    p.space_after = Pt(12)

    p2 = tf1.add_paragraph()
    p2.text = team["project_title_case"]
    p2.font.size = Pt(38)
    p2.font.bold = True
    p2.font.color.rgb = WHITE
    p2.space_after = Pt(10)

    p3 = tf1.add_paragraph()
    p3.text = f"B.Tech. Computer Science and Engineering ({team['branch']})  •  Session {team['session']}"
    p3.font.size = Pt(16)
    p3.font.color.rgb = RGBColor(220, 236, 240)

    students_lines = [f"{s['name']} ({s['roll_no']})" for s in team["students"]]
    tb2 = s1.shapes.add_textbox(Inches(0.85), Inches(3.85), Inches(11.5), Inches(2.8))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    pa = tf2.paragraphs[0]
    pa.text = f"Submitted By:   {'   |   '.join(students_lines)}"
    pa.font.size = Pt(15)
    pa.font.color.rgb = WHITE
    pa.space_after = Pt(12)

    pb = tf2.add_paragraph()
    desig = team.get("guide_designation", "")
    pb.text = f"Under the Guidance of: {team['guide_name']}" + (f" ({desig})" if desig else "")
    pb.font.size = Pt(15)
    pb.font.bold = True
    pb.font.color.rgb = RGBColor(162, 214, 226)
    pb.space_after = Pt(10)

    pc = tf2.add_paragraph()
    pc.text = "Hi-Tech Institute of Engineering and Technology, Ghaziabad (Affiliated to AKTU, Lucknow)"
    pc.font.size = Pt(14)
    pc.font.color.rgb = RGBColor(200, 224, 230)

    # Slide 2: Problem Statement & Motivation
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Problem Statement & Motivation", "Why early student performance forecasting matters")
    add_bullets(
        s2, 0.7, 1.45, 11.9, 5.2,
        [
            "Academic indicators (attendance, sessional tests, assignments, lab scores) are tracked across disconnected sheets.",
            "Manual audits for classes of 60+ students are slow, reactive, and detect struggling learners only after finals.",
            "Single-threshold rules (e.g., attendance < 75% alone) miss combined risks from low internals and active backlogs.",
            "Faculty mentors need an automated, interpretable web tool to forecast final grades early and intervene proactively.",
        ],
        font_size=19,
    )
    add_footer(s2, 2, total_slides)

    # Slide 3: Objectives & Scope
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "Project Objectives & Scope", "End-to-end engineering design goals")
    add_bullets(
        s3, 0.7, 1.4, 5.8, 5.3,
        [
            "Model 8 correlated academic & engagement features.",
            "Predict continuous score (%), letter grade (O–F), and risk tier.",
            "Provide factor-level explanations & personalized study advice.",
            "Persist history in SQLite 3 with Excel (.xlsx) / CSV export.",
        ],
        font_size=17,
        title="Core Objectives",
    )
    add_bullets(
        s3, 6.8, 1.4, 5.8, 5.3,
        [
            "Built for CSE, AIML & IT undergraduate cohorts.",
            "Supports both single-student & batch CSV class uploads.",
            "Runs fully locally on standard laptop CPU without GPU.",
            "4-tab interactive web dashboard built with FastAPI.",
        ],
        font_size=17,
        title="System Scope",
    )
    add_footer(s3, 3, total_slides)

    # Slide 4: Literature Review & Research Gap
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "Literature Review & Research Gap", "Comparison with existing academic prediction methods")
    add_table(
        s4, 0.7, 1.4, 11.9, 3.6,
        ["Method", "Type", "Advantages", "Limitations"],
        [
            ["Manual Spreadsheet Audit", "Manual", "Zero setup cost", "Reactive, slow for 60+ students"],
            ["Fixed Attendance Rule", "Rule-based", "Simple threshold check", "Ignores internals, CGPA & backlogs"],
            ["Logistic / Ridge Regression", "Linear ML", "Fast training & inference", "Misses non-linear threshold penalties"],
            ["Decision Tree", "Classical ML", "Interpretable rules", "Overfits on noisy academic records"],
            ["Gradient Boosting (Ours)", "Ensemble ML", "High accuracy + dual regression/risk", "Requires calibrated training data"],
        ],
        font_size=13.5,
    )
    add_bullets(
        s4, 0.7, 5.25, 11.9, 1.6,
        [
            "Gap Addressed: Combines dual Gradient Boosting models with a live FastAPI web app, SQLite database, batch CSV upload, and Excel reporting.",
        ],
        font_size=16,
    )
    add_footer(s4, 4, total_slides)

    # Slide 5: System Architecture
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "System Architecture", "End-to-end data flow from input to ML inference & storage")
    s5.shapes.add_picture(str(ASSETS_DIR / "fig1_architecture.png"), Inches(1.1), Inches(1.45), width=Inches(11.1))
    add_footer(s5, 5, total_slides)

    # Slide 6: Process Flowchart
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Prediction & Recommendation Flowchart", "Decision logic for risk classification and feedback")
    s6.shapes.add_picture(str(ASSETS_DIR / "fig2_flowchart.png"), Inches(1.3), Inches(1.25), height=Inches(5.65))
    add_bullets(
        s6, 6.8, 1.8, 5.8, 4.6,
        [
            "Validates all 8 features within academic bounds.",
            "Gradient Boosting Regressor forecasts final %.",
            "Gradient Boosting Classifier outputs risk probabilities.",
            "At-Risk students receive targeted remedial action tips.",
            "Results saved to SQLite 3 and exportable to Excel/CSV.",
        ],
        font_size=17,
        title="Workflow Highlights",
    )
    add_footer(s6, 6, total_slides)

    # Slide 7: Dataset & Features
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Dataset & Feature Engineering", f"{metrics['dataset_size']} student records (80% train / 20% test)")
    add_table(
        s7, 0.7, 1.4, 7.6, 5.2,
        ["Feature", "Range / Unit", "Role"],
        [
            ["Attendance (%)", "40 – 100%", "Captures mandatory threshold (<70% penalty)"],
            ["Weekly Study Hours", "2 – 42 hrs/wk", "Measures self-study consistency"],
            ["Previous CGPA", "4.0 – 10.0", "Historical academic baseline"],
            ["Internal Marks", "0 – 30", "Sessional exam performance"],
            ["Assignment Score", "0 – 20", "Continuous coursework engagement"],
            ["Lab Performance", "0 – 20", "Practical & viva proficiency"],
            ["Active Backlogs", "0 – 5", "Carry-over academic load penalty"],
            ["Extracurricular", "0 / 1", "Technical club / project activity"],
        ],
        font_size=12.5,
    )
    add_bullets(
        s7, 8.6, 1.5, 4.1, 4.9,
        [
            "O (90+): Outstanding",
            "A+ (80–89): Excellent",
            "A (70–79): Very Good",
            "B+ (60–69): Good",
            "B (50–59): Above Avg.",
            "C (40–49): Pass",
            "F (<40): Fail / At-Risk",
        ],
        font_size=15.5,
        title="AKTU Grade Mapping",
    )
    add_footer(s7, 7, total_slides)

    # Slide 8: Database & Tech Stack
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Database Schema & Technology Stack", "Relational SQLite 3 design and Python web stack")
    add_table(
        s8, 0.7, 1.45, 7.4, 4.8,
        ["Table", "Column(s)", "Type", "Purpose"],
        [
            ["students", "roll_no (PK)", "TEXT", "Unique university roll number"],
            ["students", "name, branch, semester", "TEXT / INT", "Student profile metadata"],
            ["predictions", "id (PK), roll_no (FK)", "INT / TEXT", "Linked prediction log"],
            ["predictions", "8 input features", "REAL / INT", "Academic metrics snapshot"],
            ["predictions", "predicted_score, grade, risk", "REAL / TEXT", "ML outputs & recommendations"],
        ],
        font_size=12.5,
    )
    add_bullets(
        s8, 8.4, 1.45, 4.3, 4.9,
        [
            "Backend: FastAPI + Uvicorn",
            "ML: Scikit-learn, Joblib",
            "Data: Pandas, NumPy",
            "Database: SQLite 3",
            "Export: XlsxWriter (.xlsx)",
            "Frontend: HTML5, CSS3, JS",
        ],
        font_size=16,
        title="Tech Stack",
    )
    add_footer(s8, 8, total_slides)

    # Slide 9: Live Web Dashboard Preview
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "Live Web Application Interface", "4-Tab responsive dashboard running on FastAPI")
    ui_img = ASSETS_DIR / "ui_preview.png"
    if ui_img.exists():
        s9.shapes.add_picture(str(ui_img), Inches(0.65), Inches(1.3), width=Inches(7.65))
    add_bullets(
        s9, 8.55, 1.45, 4.2, 5.2,
        [
            "Predict Performance: Instant score gauge, grade, confidence & tips.",
            "Student Records: Search/filter SQLite logs & delete entries.",
            "Batch CSV & Reports: Upload class CSVs & export Excel (.xlsx).",
            "Model Analytics: Live algorithm benchmarks & confusion matrix.",
        ],
        font_size=15,
        title="Dashboard Modules",
    )
    add_footer(s9, 9, total_slides)

    # Slide 10: Model Benchmark Results
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "Experimental Results: Algorithm Benchmarks", "80/20 stratified split & 5-fold cross-validation")
    clf_rows = [
        [r["model"], f"{r['accuracy_pct']}%", f"{r['cv_accuracy_pct']}%", f"{r['precision_pct']}%", f"{r['f1_pct']}%", f"{r['infer_ms_per_student']} ms"]
        for r in metrics["classifier_comparison"]
    ]
    add_table(
        s10, 0.7, 1.35, 11.9, 3.2,
        ["Classifier", "Test Acc.", "5-Fold CV", "Precision", "F1-Score", "Latency / Student"],
        clf_rows,
        font_size=13,
    )
    reg_rows = [
        [r["model"], f"{r['mae']}%", f"{r['rmse']}%", str(r["r2"])]
        for r in metrics["regressor_comparison"]
    ]
    add_table(
        s10, 0.7, 4.8, 7.6, 1.9,
        ["Regressor", "MAE", "RMSE", "R² Score"],
        reg_rows,
        font_size=13,
    )
    best_c = metrics["best_classifier"]
    best_r = metrics["best_regressor"]
    add_bullets(
        s10, 8.6, 4.8, 4.1, 2.0,
        [
            f"Best Classifier: {best_c['model']} ({best_c['accuracy_pct']}%)",
            f"Best Regressor: {best_r['model']} (R² = {best_r['r2']})",
            f"60-Student Batch: {metrics['batch_60_latency_ms']} ms",
        ],
        font_size=14,
        title="Key Takeaways",
    )
    add_footer(s10, 10, total_slides)

    # Slide 11: Condition-Wise Accuracy & Feature Importance
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "Condition Evaluation & Feature Importance", "Robustness across student cohorts and key academic drivers")
    s11.shapes.add_picture(str(ASSETS_DIR / "fig3_condition_accuracy.png"), Inches(0.6), Inches(1.55), width=Inches(5.9))
    s11.shapes.add_picture(str(ASSETS_DIR / "fig4_feature_importance.png"), Inches(6.75), Inches(1.55), width=Inches(5.9))
    add_bullets(
        s11, 0.7, 5.3, 11.9, 1.5,
        [
            "Previous CGPA (50.93%), Internal Marks (22.16%), and Attendance (16.58%) drive ~90% of prediction power.",
            "Maintains 94.3% accuracy on At-Risk low-attendance cohorts and 85.8% even with mid-semester imputed CGPA.",
        ],
        font_size=15,
    )
    add_footer(s11, 11, total_slides)

    # Slide 12: Conclusion, Limitations & Future Scope
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "Conclusion, Limitations & Future Scope", "Summary of project impact and next steps")
    add_bullets(
        s12, 0.7, 1.4, 5.8, 5.2,
        [
            f"Achieved {best_c['accuracy_pct']}% risk accuracy & R² = {best_r['r2']}.",
            "Replaces reactive manual audits with instant early-warning alerts.",
            "Verified via automated pytest integration tests and Excel exports.",
        ],
        font_size=16,
        title="Conclusion",
    )
    add_bullets(
        s12, 6.8, 1.4, 5.8, 5.2,
        [
            "Calibrate on historical university ERP records.",
            "Add role-based login for faculty mentors & students.",
            "Automate email/SMS alerts for At-Risk transitions.",
            "Add SHAP explanations & longitudinal semester tracking.",
        ],
        font_size=16,
        title="Future Scope",
    )
    tb_end = s12.shapes.add_textbox(Inches(0.7), Inches(6.05), Inches(11.9), Inches(0.7))
    p_end = tb_end.text_frame.paragraphs[0]
    p_end.text = "Thank You!  —  Questions & Live Demo"
    p_end.font.size = Pt(24)
    p_end.font.bold = True
    p_end.font.color.rgb = TEAL_MID
    p_end.alignment = PP_ALIGN.CENTER
    add_footer(s12, 12, total_slides)

    out_path = DOCS_DIR / "Student_Performance_Prediction_PPT.pptx"
    prs.save(out_path)
    print(f"Generated {out_path}")
    return out_path


if __name__ == "__main__":
    build_ppt()
