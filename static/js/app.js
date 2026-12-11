const PRESETS = {
  high: {
    roll_no: "2300681530001",
    name: "Aarav Sharma",
    branch: "CSE (AIML)",
    semester: 7,
    attendance_pct: 92,
    study_hours: 28,
    previous_cgpa: 9.1,
    internal_marks: 28,
    assignment_score: 19,
    lab_score: 19,
    backlogs: 0,
    extracurricular: 1,
  },
  avg: {
    roll_no: "2300681530002",
    name: "Rohan Gupta",
    branch: "CSE",
    semester: 7,
    attendance_pct: 74,
    study_hours: 14,
    previous_cgpa: 7.0,
    internal_marks: 19,
    assignment_score: 13,
    lab_score: 14,
    backlogs: 0,
    extracurricular: 0,
  },
  risk: {
    roll_no: "2300681530003",
    name: "Manish Kumar",
    branch: "IT",
    semester: 7,
    attendance_pct: 52,
    study_hours: 6,
    previous_cgpa: 5.1,
    internal_marks: 10,
    assignment_score: 7,
    lab_score: 8,
    backlogs: 3,
    extracurricular: 0,
  },
};

function riskClass(riskLevel) {
  if (riskLevel === "High Performer") return "risk-high";
  if (riskLevel === "Average") return "risk-avg";
  if (riskLevel === "At-Risk") return "risk-atrisk";
  return "risk-neutral";
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(window._toastTimer);
  window._toastTimer = setTimeout(() => toast.classList.add("hidden"), 3200);
}

// Tab switching
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.remove("active");
      b.setAttribute("aria-selected", "false");
    });
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    btn.setAttribute("aria-selected", "true");
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
  });
});

// Live labels for attendance and study hours
const attInput = document.getElementById("attendance_pct");
const hrsInput = document.getElementById("study_hours");
const syncLabels = () => {
  document.getElementById("val-att").textContent = `${attInput.value || 0}%`;
  document.getElementById("val-hrs").textContent = `${hrsInput.value || 0} hrs`;
};
attInput.addEventListener("input", syncLabels);
hrsInput.addEventListener("input", syncLabels);

// Preset buttons
document.querySelectorAll("[data-preset]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const data = PRESETS[btn.dataset.preset];
    if (!data) return;
    Object.entries(data).forEach(([key, val]) => {
      const el = document.getElementById(key);
      if (el) el.value = val;
    });
    syncLabels();
  });
});

function renderPredictionResult(data) {
  document.getElementById("result-student-meta").textContent =
    `${data.student.name} (${data.student.roll_no}) • ${data.student.branch}, Sem ${data.student.semester}`;

  const badge = document.getElementById("result-risk-badge");
  badge.textContent = data.risk_level;
  badge.className = `risk-badge ${riskClass(data.risk_level)}`;

  const score = Number(data.predicted_score);
  document.getElementById("result-score").textContent = `${score.toFixed(1)}%`;
  document.getElementById("result-grade").textContent = data.predicted_grade;
  document.getElementById("result-confidence").textContent = `${Number(data.confidence).toFixed(1)}%`;

  // Update SVG circular gauge
  const circumference = 2 * Math.PI * 56;
  const offset = circumference * (1 - Math.min(Math.max(score, 0), 100) / 100);
  const arc = document.getElementById("gauge-arc");
  arc.style.strokeDashoffset = offset.toFixed(2);
  arc.style.stroke =
    data.risk_level === "High Performer"
      ? "#1b7f5a"
      : data.risk_level === "At-Risk"
      ? "#b42318"
      : "#1f7a8c";

  // Class probabilities
  const probContainer = document.getElementById("prob-bars");
  probContainer.innerHTML = "";
  Object.entries(data.class_probabilities).forEach(([cls, prob]) => {
    const row = document.createElement("div");
    row.className = "bar-row";
    row.innerHTML = `
      <div class="bar-meta"><span>${cls}</span><strong>${Number(prob).toFixed(1)}%</strong></div>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.min(prob, 100)}%"></div></div>
    `;
    probContainer.appendChild(row);
  });

  // Top factor contributions
  const factorEl = document.getElementById("factor-chart");
  factorEl.innerHTML = "";
  data.factor_contributions.slice(0, 5).forEach((item) => {
    const sign = item.impact >= 0 ? "+" : "";
    const width = Math.min(Math.abs(item.impact) * 4, 100);
    const cls = item.impact >= 0 ? "pos" : "neg";
    const row = document.createElement("div");
    row.className = "factor-row";
    row.innerHTML = `
      <div class="bar-meta">
        <span>${item.label} (${item.value} vs avg ${item.benchmark})</span>
        <strong>${sign}${item.impact.toFixed(1)}</strong>
      </div>
      <div class="bar-track"><div class="bar-fill ${cls}" style="width:${width}%"></div></div>
    `;
    factorEl.appendChild(row);
  });

  // Recommendations
  const recEl = document.getElementById("recommendation-list");
  recEl.innerHTML = "";
  data.recommendations.forEach((tip) => {
    const li = document.createElement("li");
    li.textContent = tip;
    recEl.appendChild(li);
  });
}

document.getElementById("predict-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    roll_no: document.getElementById("roll_no").value.trim(),
    name: document.getElementById("name").value.trim(),
    branch: document.getElementById("branch").value,
    semester: Number(document.getElementById("semester").value),
    attendance_pct: Number(document.getElementById("attendance_pct").value),
    study_hours: Number(document.getElementById("study_hours").value),
    previous_cgpa: Number(document.getElementById("previous_cgpa").value),
    internal_marks: Number(document.getElementById("internal_marks").value),
    assignment_score: Number(document.getElementById("assignment_score").value),
    lab_score: Number(document.getElementById("lab_score").value),
    backlogs: Number(document.getElementById("backlogs").value),
    extracurricular: Number(document.getElementById("extracurricular").value),
    save_record: document.getElementById("save_record").checked,
  };

  try {
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Prediction failed");
    renderPredictionResult(data);
    await loadRecords();
    showToast(payload.save_record ? "Prediction computed & saved to SQLite." : "Prediction computed.");
  } catch (err) {
    showToast(err.message);
  }
});

async function loadRecords() {
  const search = document.getElementById("filter-search").value.trim();
  const branch = document.getElementById("filter-branch").value;
  const risk = document.getElementById("filter-risk").value;

  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (branch !== "All") params.set("branch", branch);
  if (risk !== "All") params.set("risk_level", risk);

  // Sync export links with active filters
  const exportParams = new URLSearchParams();
  if (branch !== "All") exportParams.set("branch", branch);
  if (risk !== "All") exportParams.set("risk_level", risk);
  const qs = exportParams.toString() ? `?${exportParams.toString()}` : "";
  document.getElementById("export-excel-link").href = `/api/export/excel${qs}`;
  document.getElementById("export-csv-link").href = `/api/export/csv${qs}`;

  const res = await fetch(`/api/records?${params.toString()}`);
  const data = await res.json();

  // Update KPIs
  const summary = data.summary;
  document.getElementById("kpi-students").textContent = summary.total_predictions;
  document.getElementById("kpi-avg-score").textContent = `${summary.average_predicted_score}%`;
  document.getElementById("kpi-high").textContent = summary.risk_counts["High Performer"] || 0;
  document.getElementById("kpi-risk").textContent = summary.risk_counts["At-Risk"] || 0;

  const tbody = document.getElementById("records-tbody");
  tbody.innerHTML = "";
  if (!data.records.length) {
    tbody.innerHTML = `<tr><td colspan="11" class="muted center-cell">No matching student records found.</td></tr>`;
    return;
  }

  data.records.forEach((rec) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${rec.roll_no}</td>
      <td><strong>${rec.name}</strong></td>
      <td>${rec.branch}</td>
      <td>${Number(rec.attendance_pct).toFixed(1)}%</td>
      <td>${Number(rec.previous_cgpa).toFixed(2)}</td>
      <td>${Number(rec.internal_marks).toFixed(1)}/30</td>
      <td>${rec.backlogs}</td>
      <td><strong>${Number(rec.predicted_score).toFixed(1)}%</strong></td>
      <td><strong>${rec.predicted_grade}</strong></td>
      <td><span class="risk-badge ${riskClass(rec.risk_level)}">${rec.risk_level}</span></td>
      <td><button type="button" class="btn-danger-ghost" data-delete-id="${rec.id}">Delete</button></td>
    `;
    tbody.appendChild(tr);
  });

  tbody.querySelectorAll("[data-delete-id]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.deleteId;
      const delRes = await fetch(`/api/records/${id}`, { method: "DELETE" });
      if (delRes.ok) {
        showToast("Record deleted.");
        loadRecords();
      }
    });
  });
}

["filter-search", "filter-branch", "filter-risk"].forEach((id) => {
  document.getElementById(id).addEventListener("input", loadRecords);
  document.getElementById(id).addEventListener("change", loadRecords);
});

// Batch CSV upload
document.getElementById("batch-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fileInput = document.getElementById("csv-file");
  if (!fileInput.files.length) return;

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  const save = document.getElementById("batch-save").checked;

  try {
    const res = await fetch(`/api/predict/batch?save_records=${save}`, {
      method: "POST",
      body: formData,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Batch prediction failed");

    const sumBox = document.getElementById("batch-summary");
    sumBox.classList.remove("hidden");
    sumBox.innerHTML = `
      <strong>Processed ${data.count} students</strong> • Class Average: <strong>${data.average_predicted_score}%</strong><br />
      High Performers: <strong>${data.risk_summary["High Performer"] || 0}</strong> |
      Average: <strong>${data.risk_summary["Average"] || 0}</strong> |
      At-Risk: <strong>${data.risk_summary["At-Risk"] || 0}</strong>
    `;

    const tbody = document.getElementById("batch-tbody");
    tbody.innerHTML = "";
    data.predictions.forEach((p) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${p.roll_no}</td>
        <td><strong>${p.name}</strong></td>
        <td>${Number(p.attendance_pct).toFixed(1)}%</td>
        <td>${Number(p.previous_cgpa).toFixed(2)}</td>
        <td><strong>${Number(p.predicted_score).toFixed(1)}%</strong></td>
        <td><strong>${p.predicted_grade}</strong></td>
        <td><span class="risk-badge ${riskClass(p.risk_level)}">${p.risk_level}</span></td>
      `;
      tbody.appendChild(tr);
    });

    if (save) await loadRecords();
    showToast(`Batch prediction completed for ${data.count} students.`);
  } catch (err) {
    showToast(err.message);
  }
});

async function loadAnalytics() {
  const res = await fetch("/api/metrics");
  const m = await res.json();

  document.getElementById("active-model-pill").textContent = `Model: ${m.best_classifier.model}`;
  document.getElementById("kpi-accuracy").textContent = `${m.best_classifier.accuracy_pct}%`;
  document.getElementById("dataset-meta").textContent =
    `Dataset: ${m.dataset_size} records (${m.train_size} train / ${m.test_size} test) • 60-student batch latency: ${m.batch_60_latency_ms} ms`;

  const clfBody = document.getElementById("clf-tbody");
  clfBody.innerHTML = "";
  m.classifier_comparison.forEach((row) => {
    const isBest = row.model === m.best_classifier.model;
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${row.model}</strong>${isBest ? " ★" : ""}</td>
      <td>${row.accuracy_pct}%</td>
      <td>${row.cv_accuracy_pct}%</td>
      <td>${row.precision_pct}%</td>
      <td>${row.f1_pct}%</td>
      <td>${row.infer_ms_per_student} ms</td>
    `;
    clfBody.appendChild(tr);
  });

  const regBody = document.getElementById("reg-tbody");
  regBody.innerHTML = "";
  m.regressor_comparison.forEach((row) => {
    const isBest = row.model === m.best_regressor.model;
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${row.model}</strong>${isBest ? " ★" : ""}</td>
      <td>${row.mae}</td>
      <td>${row.rmse}</td>
      <td>${row.r2}</td>
    `;
    regBody.appendChild(tr);
  });

  const impEl = document.getElementById("importance-bars");
  impEl.innerHTML = "";
  m.feature_importance.forEach((item) => {
    const row = document.createElement("div");
    row.className = "bar-row";
    row.innerHTML = `
      <div class="bar-meta"><span>${item.label}</span><strong>${item.importance_pct}%</strong></div>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.min(item.importance_pct * 1.8, 100)}%"></div></div>
    `;
    impEl.appendChild(row);
  });

  const condEl = document.getElementById("condition-bars");
  condEl.innerHTML = "";
  m.condition_results.forEach((c) => {
    const row = document.createElement("div");
    row.className = "bar-row";
    row.innerHTML = `
      <div class="bar-meta"><span>${c.condition} (${c.correct}/${c.samples})</span><strong>${c.accuracy_pct}%</strong></div>
      <div class="bar-track"><div class="bar-fill pos" style="width:${c.accuracy_pct}%"></div></div>
    `;
    condEl.appendChild(row);
  });

  // Confusion matrix
  const labels = m.confusion_matrix.labels;
  const mat = m.confusion_matrix.matrix;
  let cmHtml = `<table class="cm-table"><thead><tr><th>Actual \\ Pred</th>`;
  labels.forEach((l) => { cmHtml += `<th>${l}</th>`; });
  cmHtml += `</tr></thead><tbody>`;
  mat.forEach((row, i) => {
    cmHtml += `<tr><th>${labels[i]}</th>`;
    row.forEach((val, j) => {
      cmHtml += `<td class="${i === j ? "cm-diag" : ""}">${val}</td>`;
    });
    cmHtml += `</tr>`;
  });
  cmHtml += `</tbody></table>`;
  document.getElementById("confusion-matrix-wrap").innerHTML = cmHtml;
}

(async function init() {
  syncLabels();
  await Promise.all([loadRecords(), loadAnalytics()]);
  // Trigger an initial prediction preview matching the current form inputs (without saving duplicate row)
  const initPayload = {
    roll_no: document.getElementById("roll_no").value.trim(),
    name: document.getElementById("name").value.trim(),
    branch: document.getElementById("branch").value,
    semester: Number(document.getElementById("semester").value),
    attendance_pct: Number(document.getElementById("attendance_pct").value),
    study_hours: Number(document.getElementById("study_hours").value),
    previous_cgpa: Number(document.getElementById("previous_cgpa").value),
    internal_marks: Number(document.getElementById("internal_marks").value),
    assignment_score: Number(document.getElementById("assignment_score").value),
    lab_score: Number(document.getElementById("lab_score").value),
    backlogs: Number(document.getElementById("backlogs").value),
    extracurricular: Number(document.getElementById("extracurricular").value),
    save_record: false,
  };
  const res = await fetch("/api/predict", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(initPayload),
  });
  if (res.ok) {
    renderPredictionResult(await res.json());
  }
})();
