"""
Generate high-resolution (300 DPI) academic diagrams and evaluation charts
from real ML metrics for the Mini Project Report and Viva PPT.
"""

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = Path(__file__).resolve().parent
ASSETS_DIR = DOCS_DIR / "assets"
METRICS_PATH = BASE_DIR / "ml" / "metrics.json"


def create_hiet_emblem(out_path: Path) -> None:
    """Create a crisp vector-like HIET emblem matching the template cover page."""
    size = 600
    img = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2

    # Outer gear teeth
    num_teeth = 24
    outer_r = 275
    inner_r = 235
    gear_pts = []
    for i in range(num_teeth * 2):
        angle = (i * math.pi) / num_teeth
        r = outer_r if i % 2 == 0 else inner_r
        # slightly bevelled tooth pairs
        a1 = angle - (math.pi / (num_teeth * 2.4))
        a2 = angle + (math.pi / (num_teeth * 2.4))
        if i % 2 == 0:
            gear_pts.append((cx + outer_r * math.cos(a1), cy + outer_r * math.sin(a1)))
            gear_pts.append((cx + outer_r * math.cos(a2), cy + outer_r * math.sin(a2)))
        else:
            gear_pts.append((cx + inner_r * math.cos(a1), cy + inner_r * math.sin(a1)))
            gear_pts.append((cx + inner_r * math.cos(a2), cy + inner_r * math.sin(a2)))

    draw.polygon(gear_pts, fill=(64, 68, 72, 255))
    draw.ellipse((cx - 210, cy - 210, cx + 210, cy + 210), fill=(255, 255, 255, 255))
    draw.ellipse((cx - 190, cy - 190, cx + 190, cy + 190), fill=(11, 76, 92, 255))

    # Stylized rising knowledge rays / open book inside upper half
    ray_origin = (cx - 15, cy + 25)
    rays = [
        [(cx - 150, cy - 15), (cx - 10, cy + 25), (cx - 125, cy - 75)],
        [(cx - 110, cy - 95), (cx - 5, cy + 22), (cx - 65, cy - 135)],
        [(cx - 45, cy - 145), (cx + 2, cy + 20), (cx + 15, cy - 155)],
        [(cx + 35, cy - 150), (cx + 8, cy + 20), (cx + 100, cy - 115)],
        [(cx + 115, cy - 95), (cx + 12, cy + 25), (cx + 160, cy - 35)],
    ]
    for poly in rays:
        draw.polygon(poly, fill=(255, 255, 255, 255))
    # Dark inner wedges for book-page contrast
    draw.polygon([(cx - 135, cy - 25), (cx - 8, cy + 23), (cx - 105, cy - 75)], fill=(18, 28, 34, 255))
    draw.polygon([(cx - 25, cy - 130), (cx + 4, cy + 20), (cx + 10, cy - 140)], fill=(18, 28, 34, 255))
    draw.polygon([(cx + 60, cy - 120), (cx + 10, cy + 22), (cx + 125, cy - 60)], fill=(18, 28, 34, 255))

    # Lower dark banner arc for text
    draw.pieslice((cx - 190, cy - 190, cx + 190, cy + 190), start=15, end=165, fill=(11, 76, 92, 255))

    try:
        font_big = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 74)
        font_small = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
    except Exception:
        font_big = ImageFont.load_default()
        font_small = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), "HIET", font=font_big)
    tw = bbox[2] - bbox[0]
    draw.text((cx - tw / 2, cy + 36), "HIET", fill=(255, 255, 255, 255), font=font_big)

    bbox2 = draw.textbbox((0, 0), "Estd. 2004", font=font_small)
    tw2 = bbox2[2] - bbox2[0]
    draw.text((cx - tw2 / 2, cy + 118), "Estd. 2004", fill=(235, 242, 245, 255), font=font_small)

    img.save(out_path)


def _draw_box(ax, x, y, w, h, text, fontsize=9.5, lw=1.2):
    box = patches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.03",
        linewidth=lw,
        edgecolor="#111111",
        facecolor="#F8F9FA",
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fontsize, family="serif", color="#111111")


def _arrow(ax, x1, y1, x2, y2, dashed=False):
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops=dict(
            arrowstyle="->",
            color="#111111",
            lw=1.2,
            linestyle="--" if dashed else "-",
            shrinkA=2,
            shrinkB=2,
        ),
    )


def create_architecture_diagram(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9.2, 4.2), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    # Top row
    _draw_box(ax, 0.3, 3.0, 2.0, 1.0, "Student Input /\nBatch CSV Upload")
    _draw_box(ax, 2.8, 3.0, 2.0, 1.0, "Validation &\nFeature Scaling\n(8 Indicators)")
    _draw_box(ax, 5.3, 3.0, 2.1, 1.0, "ML Prediction Engine\n(Gradient Boosting\nReg. & Classifier)")
    _draw_box(ax, 7.9, 3.0, 1.8, 1.0, "Score, Grade &\nRisk Classification")

    # Bottom row
    _draw_box(ax, 1.4, 0.6, 2.2, 1.1, "Web Dashboard\n(FastAPI + HTML/JS\n4-Tab Interface)")
    _draw_box(ax, 4.4, 0.6, 2.3, 1.1, "SQLite 3 Database\n(students,\npredictions tables)")
    _draw_box(ax, 7.5, 0.6, 2.2, 1.1, "Excel / CSV Export\n& Personalized\nRecommendations")

    # Arrows
    _arrow(ax, 2.32, 3.5, 2.78, 3.5)
    _arrow(ax, 4.82, 3.5, 5.28, 3.5)
    _arrow(ax, 7.42, 3.5, 7.88, 3.5)

    # Vertical / cross links
    _arrow(ax, 8.8, 2.98, 8.6, 1.74)
    _arrow(ax, 7.88, 3.1, 6.72, 1.55)
    _arrow(ax, 6.35, 2.98, 5.55, 1.74, dashed=True)
    _arrow(ax, 4.38, 1.15, 3.62, 1.15)
    _arrow(ax, 3.62, 1.35, 4.38, 1.35)
    _arrow(ax, 1.4, 1.5, 1.1, 2.98)
    _arrow(ax, 6.72, 1.15, 7.48, 1.15)

    plt.tight_layout(pad=0.2)
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def create_flowchart_diagram(out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 7.8), dpi=300)
    ax.set_xlim(0, 6.4)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    # Start oval
    start = patches.FancyBboxPatch((2.1, 8.35), 2.2, 0.55, boxstyle="round,pad=0.05,rounding_size=0.28",
                                   edgecolor="#111", facecolor="#F4F4F4", lw=1.2)
    ax.add_patch(start)
    ax.text(3.2, 8.62, "Start", ha="center", va="center", fontsize=10, family="serif")

    _draw_box(ax, 1.5, 7.25, 3.4, 0.65, "Input Student Profile or Upload CSV", fontsize=9.5)
    _draw_box(ax, 1.5, 6.15, 3.4, 0.65, "Validate & Extract 8 Academic Features", fontsize=9.5)
    _draw_box(ax, 1.5, 5.05, 3.4, 0.65, "Predict Score (GBR) & Risk Level (GBC)", fontsize=9.5)

    # Decision diamond
    diamond = patches.Polygon([(3.2, 4.55), (4.65, 3.85), (3.2, 3.15), (1.75, 3.85)],
                              closed=True, edgecolor="#111", facecolor="#F8F9FA", lw=1.2)
    ax.add_patch(diamond)
    ax.text(3.2, 3.85, "Risk Level ==\nAt-Risk?", ha="center", va="center", fontsize=9, family="serif")

    _draw_box(ax, 0.35, 1.9, 2.45, 0.72, "Generate Remedial Alerts\n& Intervention Tips", fontsize=8.8)
    _draw_box(ax, 3.6, 1.9, 2.45, 0.72, "Generate Standard\nProgress Feedback", fontsize=8.8)

    _draw_box(ax, 1.45, 0.85, 3.5, 0.65, "Save to SQLite & Export Excel/CSV", fontsize=9.5)

    stop = patches.FancyBboxPatch((2.1, 0.08), 2.2, 0.48, boxstyle="round,pad=0.05,rounding_size=0.24",
                                  edgecolor="#111", facecolor="#F4F4F4", lw=1.2)
    ax.add_patch(stop)
    ax.text(3.2, 0.32, "Stop", ha="center", va="center", fontsize=10, family="serif")

    _arrow(ax, 3.2, 8.33, 3.2, 7.93)
    _arrow(ax, 3.2, 7.23, 3.2, 6.83)
    _arrow(ax, 3.2, 6.13, 3.2, 5.73)
    _arrow(ax, 3.2, 5.03, 3.2, 4.57)

    # Diamond branches
    ax.plot([1.75, 1.55, 1.55], [3.85, 3.85, 2.68], color="#111", lw=1.2)
    _arrow(ax, 1.55, 2.75, 1.55, 2.64)
    ax.text(1.42, 4.0, "Yes", fontsize=8.5, family="serif")

    ax.plot([4.65, 4.82, 4.82], [3.85, 3.85, 2.68], color="#111", lw=1.2)
    _arrow(ax, 4.82, 2.75, 4.82, 2.64)
    ax.text(4.72, 4.0, "No", fontsize=8.5, family="serif")

    ax.plot([1.55, 1.55, 4.82, 4.82], [1.88, 1.65, 1.65, 1.88], color="#111", lw=1.2)
    _arrow(ax, 3.2, 1.65, 3.2, 1.52)
    _arrow(ax, 3.2, 0.83, 3.2, 0.58)

    plt.tight_layout(pad=0.2)
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def create_condition_chart(metrics: dict, out_path: Path) -> None:
    conds = metrics["condition_results"]
    short_labels = [
        "Complete\nProfile",
        "High Att.\n(>= 75%)",
        "At-Risk\n(< 75% Att.)",
        "Active\nBacklogs",
        "Mid-Sem\nImputed",
    ]
    values = [c["accuracy_pct"] for c in conds]

    fig, ax = plt.subplots(figsize=(6.8, 3.6), dpi=300)
    bars = ax.bar(short_labels, values, width=0.52, color="#4B4F54", edgecolor="#111111", linewidth=0.8)
    ax.set_ylim(70, 102)
    ax.set_ylabel("Classification Accuracy (%)", fontsize=10, family="serif")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="both", labelsize=9)

    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.8, f"{val:.1f}%",
                ha="center", va="bottom", fontsize=9, family="serif")

    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def create_feature_importance_chart(metrics: dict, out_path: Path) -> None:
    items = list(reversed(metrics["feature_importance"]))
    labels = [i["label"] for i in items]
    vals = [i["importance_pct"] for i in items]

    fig, ax = plt.subplots(figsize=(6.8, 3.6), dpi=300)
    bars = ax.barh(labels, vals, height=0.58, color="#555A60", edgecolor="#111111", linewidth=0.8)
    ax.set_xlim(0, max(vals) + 10)
    ax.set_xlabel("Relative Importance (%)", fontsize=10, family="serif")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="both", labelsize=9)

    for bar, val in zip(bars, vals):
        ax.text(val + 0.8, bar.get_y() + bar.get_height() / 2, f"{val:.2f}%",
                ha="left", va="center", fontsize=8.8, family="serif")

    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    official_logo = ASSETS_DIR / "hiet_logo_official.png"
    if official_logo.exists():
        import shutil
        shutil.copyfile(official_logo, ASSETS_DIR / "hiet_logo.png")
    else:
        create_hiet_emblem(ASSETS_DIR / "hiet_logo.png")
    create_architecture_diagram(ASSETS_DIR / "fig1_architecture.png")
    create_flowchart_diagram(ASSETS_DIR / "fig2_flowchart.png")
    create_condition_chart(metrics, ASSETS_DIR / "fig3_condition_accuracy.png")
    create_feature_importance_chart(metrics, ASSETS_DIR / "fig4_feature_importance.png")
    print("Generated all assets in", ASSETS_DIR)


if __name__ == "__main__":
    main()
