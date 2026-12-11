"""
Generate the HIET / AKTU formatted Mini Project Report in both PDF and DOCX formats,
strictly following the Guidelines and Sample Report structure.
Uses a two-pass Chrome headless PDF render + pypdf inspection so Table of Contents,
List of Figures, and List of Tables contain exact verified page numbers.
"""

import json
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from pypdf import PdfReader, PdfWriter

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = Path(__file__).resolve().parent
ASSETS_DIR = DOCS_DIR / "assets"
METRICS_PATH = BASE_DIR / "ml" / "metrics.json"
TEAM_CONFIG_PATH = DOCS_DIR / "team_config.json"

CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def load_inputs():
    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    with open(TEAM_CONFIG_PATH, "r", encoding="utf-8") as f:
        team = json.load(f)
    return metrics, team


def roman(n: int) -> str:
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    res = ""
    for v, sym in vals:
        while n >= v:
            res += sym
            n -= v
    return res


def build_front_html(metrics: dict, team: dict, page_map: dict | None = None) -> str:
    if page_map is None:
        page_map = {}

    def pg(key: str, default: str = "1") -> str:
        return str(page_map.get(key, default))

    students = team["students"]
    s_names = ", ".join(s["name"] for s in students[:-1]) + f" and {students[-1]['name']}"
    s_rolls = ", ".join(s["roll_no"] for s in students)

    logo_uri = (ASSETS_DIR / "hiet_logo.png").as_uri()
    best_clf = metrics["best_classifier"]
    best_reg = metrics["best_regressor"]

    member_list_html = "\n".join(
        f"<tr><td style='width:38px'>{idx}.</td><td style='width:240px'>{s['name']}</td><td>{s['roll_no']}</td></tr>"
        for idx, s in enumerate(students, 1)
    )
    cover_submit_html = "\n".join(
        f"<tr><td style='width:54%'><strong>Name:</strong> {s['name']}</td><td><strong>Roll No.:</strong> {s['roll_no']}</td></tr>"
        for s in students
    )

    toc_entries = [
        ("", "Candidate's Declaration", pg("Candidate's Declaration", "ii")),
        ("", "Certificate", pg("Certificate", "iii")),
        ("", "Acknowledgement", pg("Acknowledgement", "iv")),
        ("", "Abstract", pg("Abstract", "v")),
        ("", "List of Figures", pg("List of Figures", "viii")),
        ("", "List of Tables", pg("List of Tables", "viii")),
        ("", "List of Abbreviations", pg("List of Abbreviations", "ix")),
        ("1", "Introduction", pg("CHAPTER 1", "1")),
        ("1.1", "Background", pg("1.1 Background", "1")),
        ("1.2", "Problem Statement", pg("1.2 Problem Statement", "1")),
        ("1.3", "Objectives", pg("1.3 Objectives", "1")),
        ("1.4", "Scope of the Project", pg("1.4 Scope of the Project", "2")),
        ("1.5", "Organisation of the Report", pg("1.5 Organisation of the Report", "2")),
        ("2", "Literature Review", pg("CHAPTER 2", "3")),
        ("2.1", "Traditional Performance Assessment Methods", pg("2.1 Traditional Performance Assessment Methods", "3")),
        ("2.2", "Machine Learning in Educational Data Mining", pg("2.2 Machine Learning in Educational Data Mining", "3")),
        ("2.3", "Feature Engineering and Predictive Models", pg("2.3 Feature Engineering and Predictive Models", "3")),
        ("2.4", "Research Gap", pg("2.4 Research Gap", "4")),
        ("3", "System Design and Methodology", pg("CHAPTER 3", "5")),
        ("3.1", "System Architecture", pg("3.1 System Architecture", "5")),
        ("3.2", "Modules of the System", pg("3.2 Modules of the System", "5")),
        ("3.3", "Flowchart", pg("3.3 Flowchart", "6")),
        ("3.4", "Database Design", pg("3.4 Database Design", "6")),
        ("3.5", "Hardware and Software Requirements", pg("3.5 Hardware and Software Requirements", "7")),
        ("4", "Implementation", pg("CHAPTER 4", "8")),
        ("4.1", "Tools and Technologies", pg("4.1 Tools and Technologies", "8")),
        ("4.2", "Dataset Generation and Preprocessing", pg("4.2 Dataset Generation and Preprocessing", "8")),
        ("4.3", "Model Training and Prediction Engine", pg("4.3 Model Training and Prediction Engine", "8")),
        ("4.4", "Web API, Persistence and Report Export", pg("4.4 Web API, Persistence and Report Export", "9")),
        ("4.5", "User Interface", pg("4.5 User Interface", "9")),
        ("4.6", "Work Division among Team Members", pg("4.6 Work Division among Team Members", "9")),
        ("5", "Results and Discussion", pg("CHAPTER 5", "10")),
        ("5.1", "Testing Setup", pg("5.1 Testing Setup", "10")),
        ("5.2", "Results", pg("5.2 Results", "10")),
        ("5.3", "Discussion", pg("5.3 Discussion", "12")),
        ("5.4", "Limitations", pg("5.4 Limitations", "12")),
        ("6", "Conclusion and Future Scope", pg("CHAPTER 6", "13")),
        ("6.1", "Conclusion", pg("6.1 Conclusion", "13")),
        ("6.2", "Future Scope", pg("6.2 Future Scope", "13")),
        ("", "References", pg("REFERENCES", "14")),
    ]
    toc_rows_html = "\n".join(
        f"<tr><td class='toc-ch'>{ch}</td><td>{title}</td><td class='toc-pg'>{pno}</td></tr>"
        for ch, title, pno in toc_entries
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>{team['project_title_case']} - Front Matter</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 2.5cm 2.5cm 2.5cm 4cm;
    @bottom-center {{
      content: counter(page, lower-roman);
      font-family: "Times New Roman", Times, serif;
      font-size: 11pt;
      color: #000000;
      vertical-align: top;
      padding-top: 8pt;
    }}
  }}
  @page :first {{
    margin: 2.2cm 2.2cm 2.2cm 2.2cm;
    @bottom-center {{ content: none; }}
  }}
  body {{
    font-family: "Times New Roman", Times, serif;
    font-size: 12pt;
    line-height: 1.5;
    color: #000000;
    margin: 0;
  }}
  .cover-page {{
    page-break-after: always;
    text-align: center;
    padding: 0.4cm 0.6cm;
  }}
  .prelim-section {{
    page-break-after: always;
  }}
  .prelim-section:last-child {{
    page-break-after: auto;
  }}
  h1.cover-title {{ font-size: 20pt; font-weight: bold; margin: 8pt 0 6pt; letter-spacing: 0.3px; }}
  h2.project-title {{ font-size: 18pt; font-weight: bold; margin: 6pt 0 10pt; text-transform: uppercase; }}
  h1.prelim-heading {{
    font-size: 16pt; font-weight: bold; text-align: center; text-transform: uppercase;
    border-bottom: 1.5px solid #000; padding-bottom: 4pt; margin: 0 0 14pt;
    page-break-after: avoid;
  }}
  p {{ text-align: justify; margin: 0 0 9pt; }}
  .single-spaced p {{ line-height: 1.25; }}
  .center {{ text-align: center; }}
  .italic {{ font-style: italic; }}
  table.plain-table {{ width: 92%; margin: 10pt auto; border-collapse: collapse; font-size: 12pt; }}
  table.plain-table td {{ padding: 3pt 6pt; vertical-align: top; }}
  table.grid-table {{
    width: 100%; border-collapse: collapse; font-size: 10.5pt; line-height: 1.22; margin-bottom: 10pt;
  }}
  table.grid-table th, table.grid-table td {{
    border: 1px solid #000000; padding: 3.5pt 6pt; text-align: left; vertical-align: top;
  }}
  table.grid-table th {{ font-weight: bold; background-color: #efefef; }}
  table.grid-table tr {{ page-break-inside: avoid; }}
  .toc-ch {{ width: 46pt; text-align: center !important; }}
  .toc-pg {{ width: 54pt; text-align: center !important; }}
  .sig-row {{ display: flex; justify-content: space-between; margin-top: 36pt; line-height: 1.35; }}
</style>
</head>
<body>

<!-- PAGE 1: COVER PAGE (INSIDE) -->
<div class="cover-page">
  <h1 class="cover-title">MINI PROJECT REPORT</h1>
  <p class="center italic" style="margin:2pt 0;">on</p>
  <h2 class="project-title">{team['project_title']}</h2>
  <p class="center italic" style="font-size:11.5pt; margin-bottom:6pt;">
    Submitted in partial fulfilment of the requirements for the award of the degree of
  </p>
  <div style="font-size:15pt; font-weight:bold; margin:4pt 0;">BACHELOR OF TECHNOLOGY</div>
  <p class="center italic" style="margin:2pt 0;">in</p>
  <div style="font-size:12.5pt; font-weight:bold; margin-bottom:20pt;">
    Computer Science and Engineering ({team['branch']})
  </div>

  <div style="font-weight:bold; margin-bottom:6pt;">Submitted By</div>
  <table class="plain-table" style="width:86%; margin:0 auto 20pt; text-align:left; line-height:1.4;">
    {cover_submit_html}
  </table>

  <div style="font-weight:bold; margin-bottom:2pt;">Under the Guidance of</div>
  <div style="margin-bottom:14pt; line-height:1.35;">
    {team['guide_name']}<br/>
    {team.get('guide_designation', '')}
  </div>

  <div style="margin:6pt 0 12pt;">
    <img src="{logo_uri}" alt="HIET Emblem" style="width:118pt; height:118pt;" />
  </div>

  <div style="font-weight:bold; font-size:11.5pt; line-height:1.38;">
    DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING<br/>
    Hi-Tech Institute of Engineering and Technology, Ghaziabad [U.P.]<br/>
    <span style="font-size:10.5pt;">Approved by AICTE and affiliated to Dr. A. P. J. Abdul Kalam Technical University, Lucknow, Uttar Pradesh</span><br/>
    Session {team['session']}
  </div>
</div>

<!-- PRELIMINARY PAGE ii: DECLARATION -->
<div class="prelim-section">
  <h1 class="prelim-heading">CANDIDATE’S DECLARATION</h1>
  <p>
    We, {s_names}, hereby affirm that this report on the Mini Project titled
    “{team['project_title_case']}” is our original and independent work. To the best of our
    knowledge and belief, it does not contain any material previously published by another
    individual, nor does it include content that has been substantially accepted for the award
    of another degree or diploma by any university or other institute of higher learning,
    except where proper acknowledgment has been provided within the text.
  </p>
  <p>
    Furthermore, we confirm that this work has been carried out with academic integrity,
    adhering to the ethical guidelines and standards of scholarly research. Any sources,
    references, or contributions from external entities have been appropriately cited and
    acknowledged.
  </p>
  <p>
    We take full responsibility for the accuracy and authenticity of the content herein and
    affirm that no portion of this submission has been fabricated, plagiarized, or misrepresented.
  </p>
  <p>
    By making this declaration, we acknowledge our commitment to academic honesty and pledge
    that this work reflects our genuine effort and intellectual contribution.
  </p>
  <p style="margin-top:16pt;"><strong>Date:</strong> {team['date']}<br/><strong>Place:</strong> {team['place']}</p>
  <div style="margin-top:14pt; font-weight:bold; margin-left:30pt;">Group Members Name</div>
  <table class="plain-table" style="margin-left:18pt;">
    {member_list_html}
  </table>
</div>

<!-- PRELIMINARY PAGE iii: CERTIFICATE -->
<div class="prelim-section">
  <h1 class="prelim-heading">CERTIFICATE</h1>
  <p>
    This is to certify that the report on the Mini Project titled “{team['project_title_case']}”,
    submitted by {s_names} (Roll No. {s_rolls}) in partial fulfilment of the requirements for the
    degree of <strong>Bachelor of Technology</strong> in the <strong>Department of Computer Science and Engineering</strong>
    at <strong>Hi-Tech Institute of Engineering and Technology, Ghaziabad (U.P.)</strong>,
    affiliated with <strong>Dr. A.P.J. Abdul Kalam Technical University, Uttar Pradesh, Lucknow</strong>
    (approved by AICTE), is a record of the candidate’s original work conducted under my supervision.
  </p>
  <p>
    The analysis and implementation carried out in this work demonstrate the candidate’s
    commitment to academic excellence and technical proficiency. The work presented showcases
    problem-solving abilities and adherence to ethical practices.
  </p>
  <p>
    The content presented in this report is authentic and, to the best of my knowledge, it has not
    been submitted for the award of any other degree.
  </p>
  <p>Issued under my supervision.</p>
  <p style="margin-top:14pt;"><strong>Date:</strong> {team['date']}</p>

  <div class="sig-row">
    <div>
      <strong>Signature of Supervisor</strong><br/>
      {team['certificate_supervisor']}<br/>
      {team.get('guide_designation', 'Assistant Professor, Dept. of CSE')}
    </div>
    <div>
      <strong>Signature of HOD</strong><br/>
      {team.get('certificate_hod', '')}
    </div>
  </div>
</div>

<!-- PRELIMINARY PAGE iv: ACKNOWLEDGEMENT -->
<div class="prelim-section">
  <h1 class="prelim-heading">ACKNOWLEDGEMENT</h1>
  <p>
    With profound gratitude, we extend our heartfelt appreciation to our esteemed guide and
    supervisor, {team['guide_name']}, for the invaluable guidance in planning and executing this
    work in a timely manner. The unwavering confidence and dynamic leadership have been
    instrumental in shaping our work. The support during challenging moments will be cherished
    always, and the insightful recommendations throughout the course of this endeavour are deeply
    appreciated.
  </p>
  <p>
    We would also like to express our sincere thanks to {team['chairman_name']} (<strong>Chairman</strong>),
    {team['director_name']} (<strong>Director</strong>), and {team['hod_name']} (<strong>Head of Department</strong>,
    Department of Computer Science and Engineering) at <strong>Hi-Tech Institute of Engineering and
    Technology, Ghaziabad (U.P.)</strong>, for their timely assistance in facilitating our work. The cooperation
    and encouragement extended by the faculty members of our department are gratefully acknowledged.
  </p>
  <p>
    Furthermore, we recognize the contributions of the <strong>laboratory staff</strong> and <strong>administrative staff</strong>
    of the department for their support and assistance.
  </p>
  <p style="margin-top:14pt;"><strong>Date:</strong> {team['date']}</p>
  <div style="margin-top:12pt; font-weight:bold; margin-left:30pt;">Group Members Name</div>
  <table class="plain-table" style="margin-left:18pt;">
    {member_list_html}
  </table>
</div>

<!-- PRELIMINARY PAGE v: ABSTRACT -->
<div class="prelim-section single-spaced">
  <h1 class="prelim-heading">ABSTRACT</h1>
  <p>
    Academic mentoring in engineering colleges frequently relies on manual inspection of
    attendance registers and end-of-semester mark sheets, which delays the identification of
    struggling learners until examinations are over. Early prediction of student performance
    allows faculty mentors to initiate timely remedial interventions and improve pass rates. This
    mini project presents a web-based Student Performance Prediction System that forecasts
    final academic percentage, expected letter grade, and risk status using machine learning.
  </p>
  <p>
    The system is implemented in Python using Scikit-learn for predictive modelling, FastAPI for
    the backend REST interface, SQLite 3 for persistent relational storage, and an interactive
    HTML/JavaScript dashboard for visualization. Each student profile is evaluated across eight
    academic indicators: attendance percentage, weekly self-study hours, previous CGPA, internal
    assessment marks, assignment score, laboratory performance, active backlogs, and
    extracurricular participation. A Gradient Boosting Regressor forecasts final marks while a
    Gradient Boosting Classifier categorises students into High Performer, Average, or At-Risk
    cohorts with personalized study recommendations. Teachers can also upload class CSV files
    for bulk evaluation and export formatted Excel reports.
  </p>
  <p>
    Evaluated on a stratified benchmark of 600 student academic records, the classifier achieved
    {best_clf['accuracy_pct']}% test accuracy ({best_clf['f1_pct']}% weighted F1-score) and the
    regressor achieved an R² score of {best_reg['r2']} with a mean absolute error of {best_reg['mae']}%.
    Batch inference for a 60-student class completed in {metrics['batch_60_latency_ms']} ms on a
    standard laptop CPU.
  </p>
  <p><strong>Keywords:</strong> Student performance prediction, educational data mining, Gradient Boosting, FastAPI, SQLite, machine learning</p>
</div>

<!-- PRELIMINARY PAGES vi-vii: TABLE OF CONTENTS -->
<div class="prelim-section">
  <h1 class="prelim-heading">TABLE OF CONTENTS</h1>
  <table class="grid-table">
    <thead>
      <tr>
        <th class="toc-ch">Chapter</th>
        <th>Title</th>
        <th class="toc-pg">Page No.</th>
      </tr>
    </thead>
    <tbody>
      {toc_rows_html}
    </tbody>
  </table>
</div>

<!-- PRELIMINARY PAGE viii: LIST OF FIGURES & LIST OF TABLES -->
<div class="prelim-section">
  <h1 class="prelim-heading">LIST OF FIGURES</h1>
  <table class="grid-table">
    <thead>
      <tr><th class="toc-ch">Figure No.</th><th>Caption</th><th class="toc-pg">Page No.</th></tr>
    </thead>
    <tbody>
      <tr><td class="toc-ch">1</td><td>System architecture of the Student Performance Prediction System</td><td class="toc-pg">{pg("Fig. 1", "5")}</td></tr>
      <tr><td class="toc-ch">2</td><td>Flowchart of the performance prediction process</td><td class="toc-pg">{pg("Fig. 2", "6")}</td></tr>
      <tr><td class="toc-ch">3</td><td>Classification accuracy under different student evaluation conditions</td><td class="toc-pg">{pg("Fig. 3", "11")}</td></tr>
      <tr><td class="toc-ch">4</td><td>Feature importance ranking from the ensemble model</td><td class="toc-pg">{pg("Fig. 4", "11")}</td></tr>
    </tbody>
  </table>

  <h1 class="prelim-heading" style="margin-top:18pt;">LIST OF TABLES</h1>
  <table class="grid-table">
    <thead>
      <tr><th class="toc-ch">Table No.</th><th>Title</th><th class="toc-pg">Page No.</th></tr>
    </thead>
    <tbody>
      <tr><td class="toc-ch">I</td><td>Comparison of existing performance evaluation and prediction methods</td><td class="toc-pg">{pg("Table I", "3")}</td></tr>
      <tr><td class="toc-ch">II</td><td>Structure of the database tables</td><td class="toc-pg">{pg("Table II", "7")}</td></tr>
      <tr><td class="toc-ch">III</td><td>Hardware and software requirements</td><td class="toc-pg">{pg("Table III", "7")}</td></tr>
      <tr><td class="toc-ch">IV</td><td>Work division among team members</td><td class="toc-pg">{pg("Table IV", "9")}</td></tr>
      <tr><td class="toc-ch">V</td><td>Benchmark comparison of machine learning algorithms</td><td class="toc-pg">{pg("Table V", "10")}</td></tr>
      <tr><td class="toc-ch">VI</td><td>Test results under different student conditions</td><td class="toc-pg">{pg("Table VI", "11")}</td></tr>
    </tbody>
  </table>
</div>

<!-- PRELIMINARY PAGE ix: LIST OF ABBREVIATIONS -->
<div class="prelim-section">
  <h1 class="prelim-heading">LIST OF ABBREVIATIONS</h1>
  <table class="grid-table">
    <thead>
      <tr><th style="width:130pt;">Abbreviation</th><th>Full Form</th></tr>
    </thead>
    <tbody>
      <tr><td>AI</td><td>Artificial Intelligence</td></tr>
      <tr><td>API</td><td>Application Programming Interface</td></tr>
      <tr><td>CGPA</td><td>Cumulative Grade Point Average</td></tr>
      <tr><td>CSV</td><td>Comma-Separated Values</td></tr>
      <tr><td>CV</td><td>Cross-Validation</td></tr>
      <tr><td>EDM</td><td>Educational Data Mining</td></tr>
      <tr><td>GBC</td><td>Gradient Boosting Classifier</td></tr>
      <tr><td>GBR</td><td>Gradient Boosting Regressor</td></tr>
      <tr><td>JSON</td><td>JavaScript Object Notation</td></tr>
      <tr><td>MAE</td><td>Mean Absolute Error</td></tr>
      <tr><td>ML</td><td>Machine Learning</td></tr>
      <tr><td>RMSE</td><td>Root Mean Squared Error</td></tr>
      <tr><td>SQL</td><td>Structured Query Language</td></tr>
      <tr><td>SVM</td><td>Support Vector Machine</td></tr>
      <tr><td>UI</td><td>User Interface</td></tr>
    </tbody>
  </table>
</div>
</body>
</html>
"""


def build_main_html(metrics: dict, team: dict) -> str:
    students = team["students"]
    fig1_uri = (ASSETS_DIR / "fig1_architecture.png").as_uri()
    fig2_uri = (ASSETS_DIR / "fig2_flowchart.png").as_uri()
    fig3_uri = (ASSETS_DIR / "fig3_condition_accuracy.png").as_uri()
    fig4_uri = (ASSETS_DIR / "fig4_feature_importance.png").as_uri()

    best_clf = metrics["best_classifier"]
    best_reg = metrics["best_regressor"]

    clf_rows_html = "\n".join(
        f"<tr><td>{r['model']}</td><td>{r['accuracy_pct']}%</td><td>{r['cv_accuracy_pct']}%</td>"
        f"<td>{r['precision_pct']}%</td><td>{r['f1_pct']}%</td><td>{r['infer_ms_per_student']} ms</td></tr>"
        for r in metrics["classifier_comparison"]
    )
    cond_rows_html = "\n".join(
        f"<tr><td>{c['condition']}</td><td>{c['samples']}</td><td>{c['correct']}</td><td>{c['accuracy_pct']}%</td></tr>"
        for c in metrics["condition_results"]
    )
    team_rows_html = "\n".join(
        f"<tr><td>{s['name']}</td><td>{s['roll_no']}</td><td>{s['contribution']}</td></tr>"
        for s in students
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>{team['project_title_case']} - Chapters</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 2.5cm 2.5cm 2.5cm 4cm;
    @bottom-center {{
      content: counter(page);
      font-family: "Times New Roman", Times, serif;
      font-size: 11pt;
      color: #000000;
      vertical-align: top;
      padding-top: 8pt;
    }}
  }}
  body {{
    font-family: "Times New Roman", Times, serif;
    font-size: 12pt;
    line-height: 1.5;
    color: #000000;
    margin: 0;
  }}
  .chapter-start {{ page-break-before: always; }}
  .first-chapter {{ page-break-before: avoid; }}
  h1.chapter-heading {{
    font-size: 18pt; font-weight: bold; text-align: center; text-transform: uppercase;
    margin: 0 0 16pt; line-height: 1.3;
  }}
  h2.section-heading {{ font-size: 14pt; font-weight: bold; margin: 14pt 0 6pt; page-break-after: avoid; }}
  h3.sub-heading {{ font-size: 12pt; font-weight: bold; margin: 10pt 0 4pt; page-break-after: avoid; }}
  p {{ text-align: justify; margin: 0 0 9pt; }}
  ul, ol {{ margin: 4pt 0 10pt 18pt; padding-left: 10pt; }}
  li {{ margin-bottom: 4pt; text-align: justify; }}
  .table-caption {{ text-align: center; font-weight: bold; font-size: 11.5pt; margin: 12pt 0 5pt; page-break-after: avoid; }}
  table.grid-table {{
    width: 100%; border-collapse: collapse; font-size: 11pt; line-height: 1.3;
    margin-bottom: 12pt; page-break-inside: avoid;
  }}
  table.grid-table th, table.grid-table td {{
    border: 1px solid #000000; padding: 5pt 7pt; text-align: left; vertical-align: top;
  }}
  table.grid-table th {{ font-weight: bold; background-color: #efefef; }}
  .figure-block {{ text-align: center; margin: 12pt 0; page-break-inside: avoid; }}
  .figure-block img {{ max-width: 94%; max-height: 280pt; height: auto; }}
  .figure-caption {{ font-weight: bold; font-size: 11pt; margin-top: 5pt; text-align: center; }}
  pre.code-snippet {{
    border: 1px solid #000000; background: #fafafa; padding: 8pt 10pt;
    font-family: "Courier New", Courier, monospace; font-size: 9.5pt; line-height: 1.35;
    white-space: pre-wrap; margin: 8pt 0 12pt; page-break-inside: avoid;
  }}
  .ref-list {{ padding-left: 0; list-style: none; line-height: 1.3; }}
  .ref-list li {{ margin-bottom: 8pt; padding-left: 26pt; text-indent: -26pt; font-size: 11.5pt; }}
</style>
</head>
<body>

  <!-- CHAPTER 1 -->
  <div class="first-chapter">
    <h1 class="chapter-heading">CHAPTER 1<br/>INTRODUCTION</h1>

    <h2 class="section-heading">1.1 Background</h2>
    <p>
      Monitoring student academic progress is a core responsibility of every engineering
      institution. In most departments, faculty mentors review attendance sheets, sessional test
      scores, assignment submissions, and laboratory records separately at the end of a semester.
      Because these indicators are scattered across spreadsheets and registers, identifying learners
      who are falling behind often occurs too late to prevent course backlogs.
    </p>
    <p>
      Advances in Educational Data Mining (EDM) and supervised machine learning allow institutions
      to combine historical academic metrics with ongoing semester engagement indicators into an
      automated early-warning platform. Lightweight Python libraries such as Scikit-learn, FastAPI,
      and SQLite make it practical to deploy a fast, reliable prediction web application on standard
      departmental hardware without costly cloud infrastructure.
    </p>

    <h2 class="section-heading">1.2 Problem Statement</h2>
    <p>
      Traditional academic tracking is reactive rather than preventive. Manual analysis of
      performance across classes of sixty or more students is time-consuming, prone to human
      oversight, and lacks quantitative risk scoring. Existing spreadsheet workflows neither predict
      expected end-semester grades nor provide personalized remediation insights. There is a clear
      need for an automated, interpretable web system that forecasts student outcomes early and
      highlights at-risk learners for timely mentoring.
    </p>

    <h2 class="section-heading">1.3 Objectives</h2>
    <p>The objectives of this mini project are:</p>
    <ol>
      <li>To design a multi-factor academic dataset incorporating attendance, study habits, internal marks, laboratory scores, and backlog history.</li>
      <li>To train and compare multiple machine learning classifiers and regressors for forecasting final percentage, letter grade, and risk category.</li>
      <li>To store student profiles and historical predictions in a relational SQLite database.</li>
      <li>To build a responsive web dashboard supporting single-student prediction, batch CSV class uploads, and Excel report export.</li>
      <li>To generate factor-level explanations and actionable study recommendations for each student.</li>
    </ol>

    <h2 class="section-heading">1.4 Scope of the Project</h2>
    <p>
      The system is designed for undergraduate engineering departments such as CSE, AIML, and IT. It
      supports single-student evaluation as well as batch prediction for full classroom cohorts of 60
      or more students via CSV upload. All preprocessing, model inference, database persistence, and
      Excel/CSV reporting run locally on the host machine without requiring external internet access.
    </p>

    <h2 class="section-heading">1.5 Organisation of the Report</h2>
    <p>
      Chapter 2 reviews traditional academic monitoring methods and machine learning techniques in
      Educational Data Mining. Chapter 3 details the system architecture, modules, flowchart, and
      database design. Chapter 4 describes the implementation of the ML engine, FastAPI backend, and
      web interface. Chapter 5 presents benchmark results and discussion. Chapter 6 concludes the
      report and outlines future scope.
    </p>
  </div>

  <!-- CHAPTER 2 -->
  <div class="chapter-start">
    <h1 class="chapter-heading">CHAPTER 2<br/>LITERATURE REVIEW</h1>

    <h2 class="section-heading">2.1 Traditional Performance Assessment Methods</h2>
    <p>
      Conventional student evaluation relies on periodic sessional marks, manual attendance audits,
      and end-semester university results [2]. While straightforward, manual threshold rules (such as
      flagging attendance below 75% in isolation) miss multi-factor interactions between low lab
      engagement, prior backlogs, and declining internal test scores. Early institutional warning
      platforms such as Purdue’s Course Signals [8] demonstrated that combining continuous behavioral
      and assessment indicators significantly improves student retention.
    </p>

    <h2 class="section-heading">2.2 Machine Learning in Educational Data Mining</h2>
    <p>
      Cortez and Silva [1] demonstrated that data mining algorithms such as Decision Trees, Support
      Vector Machines (SVM) [7], and Random Forests can accurately forecast secondary and
      university student grades when prior academic records are included. Romero and Ventura [2]
      surveyed EDM techniques and emphasized the importance of interpretable models that assist
      instructors in planning targeted interventions.
    </p>

    <h2 class="section-heading">2.3 Feature Engineering and Predictive Models</h2>
    <p>
      Tree-based ensemble algorithms—specifically Random Forest [3] and Gradient Boosting [4]—have
      emerged as strong performers on tabular academic datasets because they capture non-linear
      thresholds (such as steep grade penalties below mandatory attendance limits) without heavy
      manual scaling. Rastrollo-Guerrero et al. [9] further showed that ensemble classifiers
      outperform single linear baselines in identifying at-risk cohorts across diverse course
      structures. Scikit-learn [5] provides unified, reproducible implementations of these models.
    </p>

    <div class="table-caption">Table I: Comparison of existing performance evaluation and prediction methods</div>
    <table class="grid-table">
      <thead>
        <tr><th>Method</th><th>Type</th><th>Advantages</th><th>Limitations</th></tr>
      </thead>
      <tbody>
        <tr><td>Manual Spreadsheet Audit</td><td>Manual</td><td>Zero setup cost</td><td>Reactive, slow for large cohorts</td></tr>
        <tr><td>Fixed Attendance Threshold</td><td>Rule-based</td><td>Easy to interpret</td><td>Ignores internals, CGPA, and backlogs</td></tr>
        <tr><td>Logistic / Ridge Regression</td><td>Linear ML</td><td>Fast training, interpretable</td><td>Struggles with non-linear penalties</td></tr>
        <tr><td>Decision Tree</td><td>Classical ML</td><td>Clear decision rules</td><td>Prone to overfitting on noisy data</td></tr>
        <tr><td>Gradient Boosting Ensemble</td><td>Ensemble ML</td><td>High accuracy, captures interactions</td><td>Requires tuned depth and learning rate</td></tr>
      </tbody>
    </table>

    <h2 class="section-heading">2.4 Research Gap</h2>
    <p>
      Many academic prediction prototypes remain confined to static Jupyter notebooks without an
      accessible web interface, persistent database storage, or batch classroom reporting. Moreover,
      single-model studies often omit simultaneous score regression and risk classification, or fail
      to translate predictions into actionable advice for mentors. This project bridges those gaps by
      combining dual Gradient Boosting models with a full-stack FastAPI web dashboard, SQLite
      storage, and automated Excel export.
    </p>
  </div>

  <!-- CHAPTER 3 -->
  <div class="chapter-start">
    <h1 class="chapter-heading">CHAPTER 3<br/>SYSTEM DESIGN AND METHODOLOGY</h1>

    <h2 class="section-heading">3.1 System Architecture</h2>
    <p>
      The architecture of the Student Performance Prediction System is shown in Fig. 1. Academic
      indicators entered via the web form or uploaded through a batch CSV file pass through a
      validation and feature-extraction layer. The ML engine executes both regression (to forecast the
      final percentage) and classification (to determine academic risk probabilities). Predictions
      and personalized study recommendations are persisted in SQLite 3 and surfaced through the
      dashboard and Excel/CSV exporter.
    </p>
    <div class="figure-block">
      <img src="{fig1_uri}" alt="System Architecture Diagram" />
      <div class="figure-caption">Fig. 1: System architecture of the Student Performance Prediction System</div>
    </div>

    <h2 class="section-heading">3.2 Modules of the System</h2>
    <h3 class="sub-heading">3.2.1 Data Preprocessing and Feature Module</h3>
    <p>
      Validates eight numerical indicators (attendance percentage, weekly study hours, previous CGPA,
      internal marks, assignment score, laboratory score, active backlogs, and extracurricular
      participation) against academic bounds before passing feature vectors to the models.
    </p>
    <h3 class="sub-heading">3.2.2 Dual ML Prediction Module</h3>
    <p>
      Applies a trained Gradient Boosting Regressor to estimate the continuous end-semester score
      (mapped to AKTU letter grades O through F) and a Gradient Boosting Classifier to compute
      class probabilities across High Performer, Average, and At-Risk tiers.
    </p>
    <h3 class="sub-heading">3.2.3 Recommendation and Factor Analysis Module</h3>
    <p>
      Compares each student’s input profile against training-set benchmarks to rank the top
      influencing positive or negative indicators and generates targeted remedial guidance.
    </p>
    <h3 class="sub-heading">3.2.4 Database and Reporting Module</h3>
    <p>
      Stores student metadata and prediction history in SQLite 3 with foreign-key integrity and
      exports filtered class reports to formatted Excel (.xlsx) and CSV files.
    </p>

    <h2 class="section-heading">3.3 Flowchart</h2>
    <p>The end-to-end execution flow for single and batch predictions is illustrated in Fig. 2.</p>
    <div class="figure-block">
      <img src="{fig2_uri}" alt="Prediction Flowchart" style="max-height:265pt;" />
      <div class="figure-caption">Fig. 2: Flowchart of the performance prediction process</div>
    </div>

    <h2 class="section-heading">3.4 Database Design</h2>
    <p>
      The relational schema consists of two SQLite tables described in Table II, linked via the
      university roll number (<code>roll_no</code>) with cascading updates and deletes.
    </p>
    <div class="table-caption">Table II: Structure of the database tables</div>
    <table class="grid-table">
      <thead>
        <tr><th>Table</th><th>Field</th><th>Type</th><th>Description</th></tr>
      </thead>
      <tbody>
        <tr><td>students</td><td>roll_no (PK)</td><td>TEXT</td><td>Unique university roll number</td></tr>
        <tr><td></td><td>name</td><td>TEXT</td><td>Full name of the student</td></tr>
        <tr><td></td><td>branch</td><td>TEXT</td><td>Academic branch (CSE / AIML / IT)</td></tr>
        <tr><td></td><td>semester</td><td>INTEGER</td><td>Current semester (1–8)</td></tr>
        <tr><td>predictions</td><td>id (PK)</td><td>INTEGER</td><td>Auto-increment prediction ID</td></tr>
        <tr><td></td><td>roll_no (FK)</td><td>TEXT</td><td>References students.roll_no</td></tr>
        <tr><td></td><td>attendance_pct, ...</td><td>REAL / INT</td><td>Eight input academic feature values</td></tr>
        <tr><td></td><td>predicted_score</td><td>REAL</td><td>Forecasted final percentage (0–100)</td></tr>
        <tr><td></td><td>predicted_grade</td><td>TEXT</td><td>Predicted letter grade (O to F)</td></tr>
        <tr><td></td><td>risk_level</td><td>TEXT</td><td>High Performer / Average / At-Risk</td></tr>
        <tr><td></td><td>predicted_at</td><td>TEXT</td><td>Timestamp of prediction</td></tr>
      </tbody>
    </table>

    <h2 class="section-heading">3.5 Hardware and Software Requirements</h2>
    <div class="table-caption">Table III: Hardware and software requirements</div>
    <table class="grid-table">
      <thead>
        <tr><th>Category</th><th>Requirement</th></tr>
      </thead>
      <tbody>
        <tr><td>Processor</td><td>Intel Core i5 (8th Gen) / Apple M-series or equivalent</td></tr>
        <tr><td>RAM</td><td>8 GB minimum</td></tr>
        <tr><td>Operating System</td><td>Windows 10/11, Ubuntu 22.04, or macOS</td></tr>
        <tr><td>Language</td><td>Python 3.10+, HTML5, CSS3, JavaScript</td></tr>
        <tr><td>Libraries &amp; Frameworks</td><td>FastAPI, Uvicorn, Scikit-learn, Pandas, NumPy, Joblib, XlsxWriter</td></tr>
        <tr><td>Database</td><td>SQLite 3</td></tr>
        <tr><td>Browser</td><td>Google Chrome / Edge / Firefox</td></tr>
      </tbody>
    </table>
  </div>

  <!-- CHAPTER 4 -->
  <div class="chapter-start">
    <h1 class="chapter-heading">CHAPTER 4<br/>IMPLEMENTATION</h1>

    <h2 class="section-heading">4.1 Tools and Technologies</h2>
    <p>
      The backend is developed in Python using FastAPI [6] and Uvicorn for high-performance REST
      endpoints. Scikit-learn [5] handles feature scaling, cross-validation, regression, and
      classification. Pandas [10] and XlsxWriter process CSV uploads and generate styled Excel
      workbooks, while SQLite 3 provides zero-configuration relational persistence. The frontend uses
      semantic HTML5, responsive CSS3, and vanilla JavaScript with inline SVG gauges.
    </p>

    <h2 class="section-heading">4.2 Dataset Generation and Preprocessing</h2>
    <p>
      A stratified synthetic academic dataset of 600 engineering student records
      (<code>data/students_dataset.csv</code>) was constructed in <code>ml/generate_dataset.py</code>.
      Correlated engagement factors model realistic relationships across eight inputs alongside
      non-linear attendance threshold penalties (below 70%) and backlog penalties. The dataset is
      split 80/20 (480 training, 120 testing) using stratified sampling across risk classes.
    </p>

    <h2 class="section-heading">4.3 Model Training and Prediction Engine</h2>
    <p>
      Five classification algorithms (Logistic Regression, Decision Tree, Support Vector Machine,
      Random Forest, and Gradient Boosting) and three regression models (Ridge Regression, Random
      Forest Regressor, and Gradient Boosting Regressor) are benchmarked in
      <code>ml/train_model.py</code>. The best pipelines are serialized to
      <code>ml/model_artifacts.joblib</code>. The core inference step from
      <code>ml/predictor.py</code> is shown below:
    </p>
    <pre class="code-snippet">df = pd.DataFrame([row], columns=self.feature_cols)
raw_score = float(self.regressor.predict(df)[0])
predicted_score = round(float(np.clip(raw_score, 0.0, 100.0)), 2)
predicted_grade = score_to_grade(predicted_score)
probs = self.classifier.predict_proba(df)[0]
risk_level = score_to_risk(predicted_score) if abs(predicted_score - 50.0) &gt;= 2.5 else str(self.classifier.predict(df)[0])</pre>

    <h2 class="section-heading">4.4 Web API, Persistence and Report Export</h2>
    <p>
      <code>app.py</code> exposes REST endpoints including <code>POST /api/predict</code> for
      single-student evaluation, <code>POST /api/predict/batch</code> for multi-student CSV
      uploads, <code>GET /api/records</code> with search and branch/risk filtering,
      <code>GET /api/metrics</code> for model benchmarks, and <code>GET /api/export/excel</code>
      to download formatted spreadsheets.
    </p>

    <h2 class="section-heading">4.5 User Interface</h2>
    <p>
      The web interface is organized into four tabs: <em>Predict Performance</em> (interactive form,
      sample presets, circular score gauge, class probability bars, factor impact breakdown, and
      study recommendations), <em>Student Records</em> (searchable SQLite history and export controls),
      <em>Batch CSV &amp; Reports</em> (drag-and-drop class evaluation), and <em>Model Analytics</em>
      (live algorithm comparison, feature importance, and confusion matrix).
    </p>

    <h2 class="section-heading">4.6 Work Division among Team Members</h2>
    <div class="table-caption">Table IV: Work division among team members</div>
    <table class="grid-table">
      <thead>
        <tr><th>Member</th><th>Roll No.</th><th>Contribution</th></tr>
      </thead>
      <tbody>
        {team_rows_html}
      </tbody>
    </table>
  </div>

  <!-- CHAPTER 5 -->
  <div class="chapter-start">
    <h1 class="chapter-heading">CHAPTER 5<br/>RESULTS AND DISCUSSION</h1>

    <h2 class="section-heading">5.1 Testing Setup</h2>
    <p>
      All models were evaluated on the held-out stratified test set of 120 student profiles
      (out of 600 total records) as well as 5-fold stratified cross-validation. Latency and end-to-end
      API tests were executed on a macOS workstation with Python 3.13 without GPU acceleration.
      Automated integration tests in <code>tests/test_app.py</code> verified single prediction, batch
      CSV ingestion, SQLite CRUD operations, and Excel/CSV export integrity.
    </p>

    <h2 class="section-heading">5.2 Results</h2>
    <p>
      Table V compares the five benchmarked classification algorithms. Gradient Boosting achieved the
      highest test accuracy ({best_clf['accuracy_pct']}%) and weighted F1-score ({best_clf['f1_pct']}%)
      with an inference time of {best_clf['infer_ms_per_student']} ms per student. For continuous
      percentage prediction, Gradient Boosting Regressor achieved R² = {best_reg['r2']},
      MAE = {best_reg['mae']}%, and RMSE = {best_reg['rmse']}%. Table VI and Fig. 3 summarize
      classification accuracy across five realistic evaluation conditions, while Fig. 4 ranks
      feature importance.
    </p>

    <div class="table-caption">Table V: Benchmark comparison of machine learning algorithms</div>
    <table class="grid-table">
      <thead>
        <tr><th>Algorithm</th><th>Test Acc.</th><th>5-Fold CV</th><th>Precision</th><th>F1-Score</th><th>Latency / Student</th></tr>
      </thead>
      <tbody>
        {clf_rows_html}
      </tbody>
    </table>

    <div class="table-caption">Table VI: Test results under different student conditions</div>
    <table class="grid-table">
      <thead>
        <tr><th>Test Condition</th><th>Samples</th><th>Correct</th><th>Accuracy (%)</th></tr>
      </thead>
      <tbody>
        {cond_rows_html}
      </tbody>
    </table>

    <div class="figure-block">
      <img src="{fig3_uri}" alt="Accuracy under different test conditions" style="max-height:205pt;" />
      <div class="figure-caption">Fig. 3: Classification accuracy under different student evaluation conditions</div>
    </div>

    <div class="figure-block">
      <img src="{fig4_uri}" alt="Feature importance ranking" style="max-height:205pt;" />
      <div class="figure-caption">Fig. 4: Feature importance ranking from the ensemble model</div>
    </div>

    <h2 class="section-heading">5.3 Discussion</h2>
    <p>
      Ensemble gradient boosting outperformed single Decision Trees (80.0%) and linear models on
      non-linear academic data by capturing interactions between attendance drops, internal marks,
      and backlog accumulation. As shown in Fig. 4, Previous CGPA (50.93%), Internal Marks (22.16%),
      and Attendance (16.58%) collectively account for nearly 90% of predictive power. Even under
      simulated mid-semester conditions where prior CGPA is imputed with the cohort mean, the model
      maintained 85.8% classification accuracy. Batch evaluation of 60 students required only
      {metrics['batch_60_latency_ms']} ms.
    </p>

    <h2 class="section-heading">5.4 Limitations</h2>
    <ul>
      <li>The current model is trained on a synthetic academic distribution and should be fine-tuned on historical college ERP records before production deployment.</li>
      <li>Socio-economic, health, and personal external factors are not represented in the eight academic inputs.</li>
      <li>Mid-semester predictions without prior CGPA experience a modest accuracy drop (from 93.3% to 85.8%).</li>
      <li>The current prototype uses local SQLite storage without multi-user role authentication.</li>
    </ul>
  </div>

  <!-- CHAPTER 6 -->
  <div class="chapter-start">
    <h1 class="chapter-heading">CHAPTER 6<br/>CONCLUSION AND FUTURE SCOPE</h1>

    <h2 class="section-heading">6.1 Conclusion</h2>
    <p>
      A full-stack Student Performance Prediction System was successfully designed, implemented,
      and tested. By combining dual Gradient Boosting models for score regression and risk
      classification with a FastAPI backend, SQLite 3 database, and responsive web dashboard, the
      system achieves {best_clf['accuracy_pct']}% risk classification accuracy and R² = {best_reg['r2']}
      in score forecasting. Batch CSV prediction and automated Excel export enable faculty mentors to
      evaluate entire classes in milliseconds and deliver timely academic support.
    </p>

    <h2 class="section-heading">6.2 Future Scope</h2>
    <ul>
      <li>Training and calibrating the ensemble on multi-year historical university ERP datasets.</li>
      <li>Adding role-based authentication for faculty mentors, HODs, and student self-service portals.</li>
      <li>Integrating automated email or SMS alerts when a student’s predicted risk transitions to At-Risk.</li>
      <li>Incorporating SHAP explainability plots and semester-over-semester longitudinal tracking.</li>
      <li>Deploying the application with PostgreSQL and Docker for multi-department campus access.</li>
    </ul>
  </div>

  <!-- REFERENCES -->
  <div class="chapter-start">
    <h1 class="chapter-heading">REFERENCES</h1>
    <ul class="ref-list">
      <li>[1] P. Cortez and A. Silva, “Using data mining to predict secondary school student performance,” in <em>Proc. 5th Future Business Technology Conf. (FUBUTEC)</em>, Porto, Portugal, 2008, pp. 5–12.</li>
      <li>[2] C. Romero and S. Ventura, “Educational data mining: A review of the state of the art,” <em>IEEE Trans. Syst., Man, Cybern., Part C (Appl. Rev.)</em>, vol. 40, no. 6, pp. 601–618, Nov. 2010.</li>
      <li>[3] L. Breiman, “Random forests,” <em>Machine Learning</em>, vol. 45, no. 1, pp. 5–32, Oct. 2001.</li>
      <li>[4] J. H. Friedman, “Greedy function approximation: A gradient boosting machine,” <em>Annals of Statistics</em>, vol. 29, no. 5, pp. 1189–1232, Oct. 2001.</li>
      <li>[5] F. Pedregosa et al., “Scikit-learn: Machine learning in Python,” <em>Journal of Machine Learning Research</em>, vol. 12, pp. 2825–2830, Oct. 2011.</li>
      <li>[6] S. Ramírez, “FastAPI framework documentation,” GitHub repository, 2018. [Online]. Available: https://fastapi.tiangolo.com</li>
      <li>[7] C. Cortes and V. Vapnik, “Support-vector networks,” <em>Machine Learning</em>, vol. 20, no. 3, pp. 273–297, 1995.</li>
      <li>[8] K. E. Arnold and M. D. Pistilli, “Course Signals at Purdue: Using learning analytics to increase student success,” in <em>Proc. 2nd Int. Conf. Learning Analytics and Knowledge (LAK)</em>, 2012, pp. 267–270.</li>
      <li>[9] J. L. Rastrollo-Guerrero, J. A. Gómez-Pulido, and A. Durán-Domínguez, “Analyzing and predicting students’ performance by means of machine learning: A review,” <em>Applied Sciences</em>, vol. 10, no. 3, p. 1042, Feb. 2020.</li>
      <li>[10] W. McKinney, “Data structures for statistical computing in Python,” in <em>Proc. 9th Python in Science Conf. (SciPy)</em>, 2010, pp. 56–61.</li>
    </ul>
  </div>

</body>
</html>
"""


def render_pdf_with_chrome(html_path: Path, pdf_path: Path) -> None:
    subprocess.run(
        [
            CHROME_BIN,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def extract_page_map(front_pdf: Path, main_pdf: Path) -> dict[str, str]:
    """Scan front and main PDFs separately so Roman & Arabic page numbers are 100% exact."""
    page_map: dict[str, str] = {}

    front_reader = PdfReader(str(front_pdf))
    prelim_targets = [
        ("Candidate's Declaration", "CANDIDATE’S DECLARATION"),
        ("Certificate", "CERTIFICATE"),
        ("Acknowledgement", "ACKNOWLEDGEMENT"),
        ("Abstract", "ABSTRACT"),
        ("List of Figures", "LIST OF FIGURES"),
        ("List of Tables", "LIST OF TABLES"),
        ("List of Abbreviations", "LIST OF ABBREVIATIONS"),
    ]
    for idx, page in enumerate(front_reader.pages):
        if idx == 0:
            continue
        norm = " ".join((page.extract_text() or "").split())
        if "TABLE OF CONTENTS" in norm:
            continue
        label = roman(idx + 1)
        for key, marker in prelim_targets:
            if key not in page_map and marker in norm:
                page_map[key] = label

    main_reader = PdfReader(str(main_pdf))
    main_targets = [
        "CHAPTER 1",
        "1.1 Background",
        "1.2 Problem Statement",
        "1.3 Objectives",
        "1.4 Scope of the Project",
        "1.5 Organisation of the Report",
        "CHAPTER 2",
        "2.1 Traditional Performance Assessment Methods",
        "2.2 Machine Learning in Educational Data Mining",
        "2.3 Feature Engineering and Predictive Models",
        "2.4 Research Gap",
        "CHAPTER 3",
        "3.1 System Architecture",
        "3.2 Modules of the System",
        "3.3 Flowchart",
        "3.4 Database Design",
        "3.5 Hardware and Software Requirements",
        "CHAPTER 4",
        "4.1 Tools and Technologies",
        "4.2 Dataset Generation and Preprocessing",
        "4.3 Model Training and Prediction Engine",
        "4.4 Web API, Persistence and Report Export",
        "4.5 User Interface",
        "4.6 Work Division among Team Members",
        "CHAPTER 5",
        "5.1 Testing Setup",
        "5.2 Results",
        "5.3 Discussion",
        "5.4 Limitations",
        "CHAPTER 6",
        "6.1 Conclusion",
        "6.2 Future Scope",
        "REFERENCES",
        "Fig. 1",
        "Fig. 2",
        "Fig. 3",
        "Fig. 4",
        "Table I:",
        "Table II:",
        "Table III:",
        "Table IV:",
        "Table V:",
        "Table VI:",
    ]
    for idx, page in enumerate(main_reader.pages):
        norm = " ".join((page.extract_text() or "").split())
        label = str(idx + 1)
        for t in main_targets:
            clean_key = t.rstrip(":")
            if clean_key not in page_map and t in norm:
                page_map[clean_key] = label

    return page_map


def _set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def _add_page_borders(section):
    sectPr = section._sectPr
    pgBorders = OxmlElement("w:pgBorders")
    pgBorders.set(qn("w:offsetFrom"), "page")
    for border_name in ("top", "left", "bottom", "right"):
        b = OxmlElement(f"w:{border_name}")
        b.set(qn("w:val"), "double")
        b.set(qn("w:sz"), "12")
        b.set(qn("w:space"), "24")
        b.set(qn("w:color"), "000000")
        pgBorders.append(b)
    sectPr.append(pgBorders)


def build_docx_report(metrics: dict, team: dict, page_map: dict, out_docx: Path) -> None:
    """Create an editable Microsoft Word (.docx) version matching the same structure & formatting."""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style.paragraph_format.line_spacing = 1.5

    for sec in doc.sections:
        sec.page_width = Cm(21.0)
        sec.page_height = Cm(29.7)
        sec.left_margin = Cm(4.0)
        sec.right_margin = Cm(2.5)
        sec.top_margin = Cm(2.5)
        sec.bottom_margin = Cm(2.5)
        _add_page_borders(sec)

    def add_centered(text: str, size: int = 12, bold: bool = False, italic: bool = False, after: int = 6):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(after)
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.bold = bold
        run.italic = italic
        return p

    def add_body(text: str, spacing: float = 1.5):
        p = doc.add_paragraph(text)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.line_spacing = spacing
        p.paragraph_format.space_after = Pt(6)
        return p

    def add_heading_chapter(title: str):
        p = add_centered(title, size=18, bold=True, after=12)
        p.paragraph_format.space_before = Pt(4)

    def add_heading_sec(title: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        r = p.add_run(title)
        r.font.name = "Times New Roman"
        r.font.size = Pt(14)
        r.bold = True

    def add_heading_sub(title: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(title)
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
        r.bold = True

    def add_styled_table(headers: list[str], rows: list[list[str]], caption: str | None = None):
        if caption:
            add_centered(caption, size=11, bold=True, after=4)
        tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.style = "Table Grid"
        for j, h in enumerate(headers):
            cell = tbl.rows[0].cells[j]
            cell.text = h
            _set_cell_shading(cell, "EFEFEF")
            for p in cell.paragraphs:
                p.paragraph_format.line_spacing = 1.15
                for r in p.runs:
                    r.bold = True
                    r.font.size = Pt(11)
        for i, row in enumerate(rows, start=1):
            for j, val in enumerate(row):
                cell = tbl.rows[i].cells[j]
                cell.text = str(val)
                for p in cell.paragraphs:
                    p.paragraph_format.line_spacing = 1.15
                    for r in p.runs:
                        r.font.size = Pt(11)
        doc.add_paragraph().paragraph_format.space_after = Pt(4)

    students = team["students"]
    s_names = ", ".join(s["name"] for s in students[:-1]) + f" and {students[-1]['name']}"
    s_rolls = ", ".join(s["roll_no"] for s in students)
    best_clf = metrics["best_classifier"]
    best_reg = metrics["best_regressor"]

    # Cover Page
    add_centered("MINI PROJECT REPORT", size=20, bold=True, after=4)
    add_centered("on", size=12, italic=True, after=4)
    add_centered(team["project_title"], size=18, bold=True, after=8)
    add_centered("Submitted in partial fulfilment of the requirements for the award of the degree of", size=11, italic=True, after=4)
    add_centered("BACHELOR OF TECHNOLOGY", size=15, bold=True, after=2)
    add_centered("in", size=12, italic=True, after=2)
    add_centered(f"Computer Science and Engineering ({team['branch']})", size=12, bold=True, after=14)
    add_centered("Submitted By", size=12, bold=True, after=6)

    sub_tbl = doc.add_table(rows=len(students), cols=2)
    for i, s in enumerate(students):
        sub_tbl.rows[i].cells[0].text = f"Name: {s['name']}"
        sub_tbl.rows[i].cells[1].text = f"Roll No.: {s['roll_no']}"
    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    add_centered("Under the Guidance of", size=12, bold=True, after=2)
    add_centered(f"{team['guide_name']}\n{team.get('guide_designation', '')}", size=12, after=8)
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(ASSETS_DIR / "hiet_logo.png"), width=Inches(1.5))

    add_centered("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", size=12, bold=True, after=2)
    add_centered("Hi-Tech Institute of Engineering and Technology, Ghaziabad [U.P.]", size=12, bold=True, after=2)
    add_centered("Approved by AICTE and affiliated to Dr. A. P. J. Abdul Kalam Technical University, Lucknow, Uttar Pradesh", size=10, bold=True, after=2)
    add_centered(f"Session {team['session']}", size=12, bold=True, after=0)
    doc.add_page_break()

    # Declaration
    add_centered("CANDIDATE’S DECLARATION", size=16, bold=True, after=12)
    add_body(
        f"We, {s_names}, hereby affirm that this report on the Mini Project titled “{team['project_title_case']}” "
        "is our original and independent work. To the best of our knowledge and belief, it does not contain any material "
        "previously published by another individual, nor does it include content that has been substantially accepted for "
        "the award of another degree or diploma by any university or other institute of higher learning, except where proper "
        "acknowledgment has been provided within the text."
    )
    add_body(
        "Furthermore, we confirm that this work has been carried out with academic integrity, adhering to the ethical "
        "guidelines and standards of scholarly research. Any sources, references, or contributions from external entities "
        "have been appropriately cited and acknowledged."
    )
    add_body(f"Date: {team['date']}\nPlace: {team['place']}")
    add_styled_table(["#", "Student Name", "Roll No."], [[str(i), s["name"], s["roll_no"]] for i, s in enumerate(students, 1)])
    doc.add_page_break()

    # Certificate
    add_centered("CERTIFICATE", size=16, bold=True, after=12)
    add_body(
        f"This is to certify that the report on the Mini Project titled “{team['project_title_case']}”, submitted by "
        f"{s_names} (Roll No. {s_rolls}) in partial fulfilment of the requirements for the degree of Bachelor of Technology "
        "in the Department of Computer Science and Engineering at Hi-Tech Institute of Engineering and Technology, Ghaziabad (U.P.), "
        "affiliated with Dr. A.P.J. Abdul Kalam Technical University, Uttar Pradesh, Lucknow (approved by AICTE), is a record of "
        "the candidate’s original work conducted under my supervision."
    )
    add_body(f"Issued under my supervision.\nDate: {team['date']}")
    add_styled_table(
        ["Signature of Supervisor", "Signature of HOD"],
        [[f"{team['certificate_supervisor']}\n{team.get('guide_designation', 'Assistant Professor, Dept. of CSE')}", team.get("certificate_hod", "")]],
    )
    doc.add_page_break()

    # Acknowledgement
    add_centered("ACKNOWLEDGEMENT", size=16, bold=True, after=12)
    add_body(
        f"With profound gratitude, we extend our heartfelt appreciation to our esteemed guide and supervisor, "
        f"{team['guide_name']}, for the invaluable guidance in planning and executing this work in a timely manner."
    )
    add_body(
        f"We would also like to express our sincere thanks to {team['chairman_name']} (Chairman), {team['director_name']} "
        f"(Director), and {team['hod_name']} (Head of Department, Computer Science and Engineering) at Hi-Tech Institute "
        "of Engineering and Technology, Ghaziabad (U.P.), for their timely assistance in facilitating our work."
    )
    add_body(f"Date: {team['date']}")
    doc.add_page_break()

    # Abstract
    add_centered("ABSTRACT", size=16, bold=True, after=12)
    add_body(
        "Academic mentoring in engineering colleges frequently relies on manual inspection of attendance registers and "
        "end-of-semester mark sheets, which delays the identification of struggling learners until examinations are over. "
        "This mini project presents a web-based Student Performance Prediction System that forecasts final academic percentage, "
        "expected letter grade, and risk status using machine learning.",
        spacing=1.15,
    )
    add_body(
        f"The system is developed in Python using Scikit-learn, FastAPI, SQLite 3, and an interactive HTML/JavaScript dashboard. "
        f"Evaluated on 600 student records, the Gradient Boosting Classifier achieved {best_clf['accuracy_pct']}% test accuracy "
        f"and the Gradient Boosting Regressor achieved R² = {best_reg['r2']} (MAE = {best_reg['mae']}%).",
        spacing=1.15,
    )
    add_body("Keywords: Student performance prediction, educational data mining, Gradient Boosting, FastAPI, SQLite, machine learning", spacing=1.15)
    doc.add_page_break()

    # Chapter 1
    add_heading_chapter("CHAPTER 1\nINTRODUCTION")
    add_heading_sec("1.1 Background")
    add_body(
        "Monitoring student academic progress is a core responsibility of every engineering institution. Combining historical "
        "academic indicators with ongoing semester metrics via supervised machine learning enables proactive early-warning mentoring."
    )
    add_heading_sec("1.2 Problem Statement")
    add_body(
        "Traditional academic tracking is reactive rather than preventive. Manual analysis across classes of 60+ students is slow "
        "and overlooks multi-factor interactions among attendance, internal marks, laboratory scores, and active backlogs."
    )
    add_heading_sec("1.3 Objectives")
    for obj in [
        "Build a multi-factor engineering academic dataset and preprocessing pipeline.",
        "Train and benchmark multiple ML classifiers and regressors for grade and risk prediction.",
        "Store student profiles and predictions in a relational SQLite 3 database.",
        "Provide a responsive web dashboard with single prediction, batch CSV upload, and Excel export.",
    ]:
        doc.add_paragraph(obj, style="List Bullet")
    add_heading_sec("1.4 Scope of the Project")
    add_body("Designed for CSE, AIML, and IT cohorts of 60+ students, running fully offline on standard departmental laptops.")
    add_heading_sec("1.5 Organisation of the Report")
    add_body("Chapter 2 covers Literature Review, Chapter 3 System Design, Chapter 4 Implementation, Chapter 5 Results, and Chapter 6 Conclusion.")
    doc.add_page_break()

    # Chapter 2
    add_heading_chapter("CHAPTER 2\nLITERATURE REVIEW")
    add_heading_sec("2.1 Traditional Performance Assessment Methods")
    add_body("Conventional threshold checks rely on single metrics such as attendance alone, missing combined risk signals [2], [8].")
    add_heading_sec("2.2 Machine Learning in Educational Data Mining")
    add_body("Cortez and Silva [1] and Romero and Ventura [2] established that supervised ML predicts student grades reliably.")
    add_heading_sec("2.3 Feature Engineering and Predictive Models")
    add_body("Ensemble tree methods like Random Forest [3] and Gradient Boosting [4] capture non-linear academic thresholds effectively [9].")
    add_styled_table(
        ["Method", "Type", "Advantages", "Limitations"],
        [
            ["Manual Spreadsheet Audit", "Manual", "Zero setup cost", "Reactive, slow for large cohorts"],
            ["Fixed Attendance Threshold", "Rule-based", "Simple rules", "Ignores internals and backlogs"],
            ["Logistic / Ridge Regression", "Linear ML", "Fast inference", "Misses non-linear interactions"],
            ["Gradient Boosting Ensemble", "Ensemble ML", "High accuracy", "Needs hyperparameter tuning"],
        ],
        caption="Table I: Comparison of existing performance evaluation and prediction methods",
    )
    add_heading_sec("2.4 Research Gap")
    add_body("Most student projects stop at offline scripts; this project delivers dual regression + classification inside a live FastAPI web app with SQLite persistence and Excel export.")
    doc.add_page_break()

    # Chapter 3
    add_heading_chapter("CHAPTER 3\nSYSTEM DESIGN AND METHODOLOGY")
    add_heading_sec("3.1 System Architecture")
    add_body("Student inputs or batch CSV rows flow through validation into dual Gradient Boosting models and SQLite storage (Fig. 1).")
    p_fig1 = doc.add_paragraph()
    p_fig1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig1.add_run().add_picture(str(ASSETS_DIR / "fig1_architecture.png"), width=Inches(5.4))
    add_centered("Fig. 1: System architecture of the Student Performance Prediction System", size=11, bold=True, after=8)

    add_heading_sec("3.2 Modules of the System")
    add_heading_sub("3.2.1 Data Preprocessing and Feature Module")
    add_body("Validates 8 numeric indicators before passing feature vectors to the prediction pipeline.")
    add_heading_sub("3.2.2 Dual ML Prediction Module")
    add_body("Uses Gradient Boosting Regressor for final percentage and Gradient Boosting Classifier for risk classification.")
    add_heading_sub("3.2.3 Recommendation and Factor Analysis Module")
    add_body("Ranks feature deviations against cohort benchmarks and generates targeted study advice.")
    add_heading_sub("3.2.4 Database and Reporting Module")
    add_body("Persists records in SQLite 3 and exports formatted Excel (.xlsx) and CSV reports.")

    add_heading_sec("3.3 Flowchart")
    p_fig2 = doc.add_paragraph()
    p_fig2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig2.add_run().add_picture(str(ASSETS_DIR / "fig2_flowchart.png"), width=Inches(3.6))
    add_centered("Fig. 2: Flowchart of the performance prediction process", size=11, bold=True, after=8)

    add_heading_sec("3.4 Database Design")
    add_styled_table(
        ["Table", "Field", "Type", "Description"],
        [
            ["students", "roll_no (PK)", "TEXT", "Unique university roll number"],
            ["students", "name, branch, semester", "TEXT / INT", "Student metadata"],
            ["predictions", "id (PK), roll_no (FK)", "INT / TEXT", "Linked prediction record"],
            ["predictions", "predicted_score, grade, risk_level", "REAL / TEXT", "Model outputs and timestamp"],
        ],
        caption="Table II: Structure of the database tables",
    )
    add_heading_sec("3.5 Hardware and Software Requirements")
    add_styled_table(
        ["Category", "Requirement"],
        [
            ["Processor & RAM", "Intel Core i5 (8th Gen) / Apple Silicon, 8 GB RAM"],
            ["Language & Backend", "Python 3.10+, FastAPI, Uvicorn, SQLite 3"],
            ["ML & Reporting", "Scikit-learn, Pandas, NumPy, Joblib, XlsxWriter"],
        ],
        caption="Table III: Hardware and software requirements",
    )
    doc.add_page_break()

    # Chapter 4
    add_heading_chapter("CHAPTER 4\nIMPLEMENTATION")
    add_heading_sec("4.1 Tools and Technologies")
    add_body("Built using Python, FastAPI [6], Scikit-learn [5], Pandas [10], SQLite 3, and responsive HTML/CSS/JS.")
    add_heading_sec("4.2 Dataset Generation and Preprocessing")
    add_body("600 student records were generated with correlated academic factors and split 80/20 via stratified sampling.")
    add_heading_sec("4.3 Model Training and Prediction Engine")
    add_body("Five classifiers and three regressors were benchmarked in ml/train_model.py and serialized to ml/model_artifacts.joblib.")
    add_heading_sec("4.4 Web API, Persistence and Report Export")
    add_body("FastAPI exposes /api/predict, /api/predict/batch, /api/records, /api/metrics, and /api/export/excel endpoints.")
    add_heading_sec("4.5 User Interface")
    add_body("The dashboard offers four tabs: Predict Performance, Student Records, Batch CSV & Reports, and Model Analytics.")
    add_heading_sec("4.6 Work Division among Team Members")
    add_styled_table(
        ["Member", "Roll No.", "Contribution"],
        [[s["name"], s["roll_no"], s["contribution"]] for s in students],
        caption="Table IV: Work division among team members",
    )
    doc.add_page_break()

    # Chapter 5
    add_heading_chapter("CHAPTER 5\nRESULTS AND DISCUSSION")
    add_heading_sec("5.1 Testing Setup")
    add_body("Evaluated on 120 held-out test profiles and 5-fold cross-validation; verified end-to-end via pytest.")
    add_heading_sec("5.2 Results")
    add_styled_table(
        ["Algorithm", "Test Acc.", "5-Fold CV", "Precision", "F1-Score", "Latency"],
        [
            [r["model"], f"{r['accuracy_pct']}%", f"{r['cv_accuracy_pct']}%", f"{r['precision_pct']}%", f"{r['f1_pct']}%", f"{r['infer_ms_per_student']} ms"]
            for r in metrics["classifier_comparison"]
        ],
        caption="Table V: Benchmark comparison of machine learning algorithms",
    )
    add_styled_table(
        ["Test Condition", "Samples", "Correct", "Accuracy (%)"],
        [[c["condition"], str(c["samples"]), str(c["correct"]), f"{c['accuracy_pct']}%"] for c in metrics["condition_results"]],
        caption="Table VI: Test results under different student conditions",
    )
    p_fig3 = doc.add_paragraph()
    p_fig3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig3.add_run().add_picture(str(ASSETS_DIR / "fig3_condition_accuracy.png"), width=Inches(4.8))
    add_centered("Fig. 3: Classification accuracy under different student evaluation conditions", size=11, bold=True, after=8)

    p_fig4 = doc.add_paragraph()
    p_fig4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_fig4.add_run().add_picture(str(ASSETS_DIR / "fig4_feature_importance.png"), width=Inches(4.8))
    add_centered("Fig. 4: Feature importance ranking from the ensemble model", size=11, bold=True, after=8)

    add_heading_sec("5.3 Discussion")
    add_body(
        f"Gradient Boosting achieved {best_clf['accuracy_pct']}% accuracy (regressor R² = {best_reg['r2']}, MAE = {best_reg['mae']}%), "
        f"with batch 60-student prediction completing in {metrics['batch_60_latency_ms']} ms."
    )
    add_heading_sec("5.4 Limitations")
    for lim in [
        "Trained on synthetic distributions; should be calibrated on historical university ERP records.",
        "Mid-semester prediction without prior CGPA reduces accuracy from 93.3% to 85.8%.",
        "External personal or health factors are outside the eight academic inputs.",
    ]:
        doc.add_paragraph(lim, style="List Bullet")
    doc.add_page_break()

    # Chapter 6 & References
    add_heading_chapter("CHAPTER 6\nCONCLUSION AND FUTURE SCOPE")
    add_heading_sec("6.1 Conclusion")
    add_body(
        f"The Student Performance Prediction System successfully predicts student scores (R² = {best_reg['r2']}) and "
        f"academic risk ({best_clf['accuracy_pct']}% accuracy) in a responsive FastAPI + SQLite web dashboard."
    )
    add_heading_sec("6.2 Future Scope")
    for fut in [
        "Calibrate models on multi-year institutional ERP datasets.",
        "Add role-based login for mentors, HODs, and students.",
        "Integrate automated SMS/email alerts and SHAP explainability charts.",
    ]:
        doc.add_paragraph(fut, style="List Bullet")

    add_heading_chapter("REFERENCES")
    refs = [
        "[1] P. Cortez and A. Silva, “Using data mining to predict secondary school student performance,” FUBUTEC, pp. 5–12, 2008.",
        "[2] C. Romero and S. Ventura, “Educational data mining: A review of the state of the art,” IEEE Trans. SMC-C, vol. 40, no. 6, pp. 601–618, 2010.",
        "[3] L. Breiman, “Random forests,” Machine Learning, vol. 45, no. 1, pp. 5–32, 2001.",
        "[4] J. H. Friedman, “Greedy function approximation: A gradient boosting machine,” Annals of Statistics, vol. 29, no. 5, pp. 1189–1232, 2001.",
        "[5] F. Pedregosa et al., “Scikit-learn: Machine learning in Python,” JMLR, vol. 12, pp. 2825–2830, 2011.",
        "[6] S. Ramírez, “FastAPI framework documentation,” https://fastapi.tiangolo.com, 2018.",
        "[7] C. Cortes and V. Vapnik, “Support-vector networks,” Machine Learning, vol. 20, no. 3, pp. 273–297, 1995.",
        "[8] K. E. Arnold and M. D. Pistilli, “Course Signals at Purdue,” LAK, pp. 267–270, 2012.",
        "[9] J. L. Rastrollo-Guerrero et al., “Analyzing and predicting students’ performance by means of machine learning,” Applied Sciences, vol. 10, no. 3, 2020.",
        "[10] W. McKinney, “Data structures for statistical computing in Python,” SciPy, pp. 56–61, 2010.",
    ]
    for r in refs:
        add_body(r, spacing=1.2)

    doc.save(out_docx)


def render_border_overlay(border_html: Path, border_pdf: Path) -> None:
    """Create a 1-page transparent A4 vector PDF with a broad double-line outer frame."""
    svg_html = """<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<style>
  @page { size: A4 portrait; margin: 0; }
  html, body { margin: 0; padding: 0; width: 210mm; height: 297mm; background: transparent; }
</style>
</head>
<body>
  <svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">
    <rect x="9.5" y="9.5" width="191" height="278" fill="none" stroke="#000000" stroke-width="0.7" />
    <rect x="10.7" y="10.7" width="188.6" height="275.6" fill="none" stroke="#000000" stroke-width="0.35" />
  </svg>
</body>
</html>
"""
    border_html.write_text(svg_html, encoding="utf-8")
    render_pdf_with_chrome(border_html, border_pdf)


def main() -> None:
    metrics, team = load_inputs()
    front_html = DOCS_DIR / "_front_build.html"
    main_html = DOCS_DIR / "_main_build.html"
    border_html = DOCS_DIR / "_border_build.html"
    front_pdf = DOCS_DIR / "_front_build.pdf"
    main_pdf = DOCS_DIR / "_main_build.pdf"
    border_pdf = DOCS_DIR / "_border_build.pdf"
    pdf_path = DOCS_DIR / "Mini_Project_Report.pdf"
    docx_path = DOCS_DIR / "Mini_Project_Report.docx"

    # Render main body first (starts cleanly at page 1)
    main_html.write_text(build_main_html(metrics, team), encoding="utf-8")
    render_pdf_with_chrome(main_html, main_pdf)

    # Pass 1 of front matter to determine exact prelim Roman pages
    front_html.write_text(build_front_html(metrics, team, page_map=None), encoding="utf-8")
    render_pdf_with_chrome(front_html, front_pdf)

    page_map = extract_page_map(front_pdf, main_pdf)

    # Pass 2 of front matter with exact verified Roman & Arabic page numbers
    front_html.write_text(build_front_html(metrics, team, page_map=page_map), encoding="utf-8")
    render_pdf_with_chrome(front_html, front_pdf)

    # Render broad double-line border overlay & merge onto every page
    render_border_overlay(border_html, border_pdf)
    border_reader = PdfReader(str(border_pdf))
    border_page = border_reader.pages[0]

    writer = PdfWriter()
    for p in PdfReader(str(front_pdf)).pages:
        p.merge_page(border_page)
        writer.add_page(p)
    for p in PdfReader(str(main_pdf)).pages:
        p.merge_page(border_page)
        writer.add_page(p)
    with open(pdf_path, "wb") as f:
        writer.write(f)

    for tmp in (front_html, main_html, border_html, front_pdf, main_pdf, border_pdf):
        tmp.unlink(missing_ok=True)

    # Also build editable DOCX
    build_docx_report(metrics, team, page_map, docx_path)
    print(f"Generated {pdf_path} and {docx_path}")
    print("Resolved page map sample:", {k: page_map[k] for k in list(page_map)[:14]})


if __name__ == "__main__":
    main()
