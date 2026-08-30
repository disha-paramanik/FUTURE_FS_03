/* ==========================================================================
   script.js
   Handles: resume upload UI, calling the Flask API, storing results in
   sessionStorage, and rendering the results dashboard + candidate detail
   modal. Kept dependency-free (vanilla JS) for simplicity.
   ========================================================================== */

const RESULTS_STORAGE_KEY = "resumeScreeningResults";

/* ---------------------------- Screening page ---------------------------- */

let selectedFiles = [];

function initScreeningPage() {
  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("fileInput");
  const fileList = document.getElementById("fileList");
  const analyzeBtn = document.getElementById("analyzeBtn");

  if (!dropzone) return; // Not on the screening page

  dropzone.addEventListener("click", () => fileInput.click());

  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });

  dropzone.addEventListener("dragleave", () => {
    dropzone.classList.remove("dragover");
  });

  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    addFiles(e.dataTransfer.files);
  });

  fileInput.addEventListener("change", (e) => {
    addFiles(e.target.files);
    fileInput.value = ""; // allow re-selecting the same file
  });

  function addFiles(fileListObj) {
    for (const file of fileListObj) {
      if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
        showAlert(`"${file.name}" was skipped — only PDF files are supported.`, "error");
        continue;
      }
      const alreadyAdded = selectedFiles.some(
        (f) => f.name === file.name && f.size === file.size
      );
      if (!alreadyAdded) selectedFiles.push(file);
    }
    renderFileList();
  }

  function renderFileList() {
    fileList.innerHTML = "";
    selectedFiles.forEach((file, idx) => {
      const chip = document.createElement("div");
      chip.className = "file-chip";
      chip.innerHTML = `
        <span class="file-name">📄 ${escapeHtml(file.name)}</span>
        <button class="remove-file" data-idx="${idx}" title="Remove">✕</button>
      `;
      fileList.appendChild(chip);
    });

    fileList.querySelectorAll(".remove-file").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        const idx = parseInt(e.target.getAttribute("data-idx"), 10);
        selectedFiles.splice(idx, 1);
        renderFileList();
      });
    });
  }

  analyzeBtn.addEventListener("click", async () => {
    const jd = document.getElementById("jobDescription").value.trim();
    clearAlert();

    if (!jd) {
      showAlert("Please paste a job description before analyzing.", "error");
      return;
    }
    if (selectedFiles.length === 0) {
      showAlert("Please upload at least one PDF resume.", "error");
      return;
    }

    const formData = new FormData();
    formData.append("job_description", jd);
    selectedFiles.forEach((file) => formData.append("resumes", file));

    setLoading(true);

    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();

      if (!response.ok) {
        showAlert(data.error || "Something went wrong while analyzing candidates.", "error");
        setLoading(false);
        return;
      }

      sessionStorage.setItem(RESULTS_STORAGE_KEY, JSON.stringify(data));
      window.location.href = "/results";
    } catch (err) {
      showAlert("Could not reach the server. Is the Flask app running?", "error");
      setLoading(false);
    }
  });

  function setLoading(isLoading) {
    analyzeBtn.disabled = isLoading;
    document.getElementById("loadingIndicator").style.display = isLoading ? "flex" : "none";
  }
}

function showAlert(message, type) {
  const box = document.getElementById("alertBox");
  if (!box) return;
  box.innerHTML = `<div class="alert alert-${type}">${escapeHtml(message)}</div>`;
}

function clearAlert() {
  const box = document.getElementById("alertBox");
  if (box) box.innerHTML = "";
}

/* ---------------------------- Results page ---------------------------- */

function initResultsPage() {
  const tableBody = document.getElementById("rankTableBody");
  if (!tableBody) return; // Not on the results page

  const raw = sessionStorage.getItem(RESULTS_STORAGE_KEY);
  if (!raw) {
    document.getElementById("emptyState").style.display = "block";
    document.querySelector(".table-wrap").style.display = "none";
    return;
  }

  const data = JSON.parse(raw);
  renderWarnings(data.warnings);
  renderSummary(data.summary);
  renderTable(data.candidates);
  setupModal(data.candidates);
}

function renderWarnings(warnings) {
  const box = document.getElementById("warningsBox");
  if (!box || !warnings || warnings.length === 0) return;
  box.innerHTML = warnings
    .map((w) => `<div class="alert alert-warning">${escapeHtml(w)}</div>`)
    .join("");
}

function renderSummary(summary) {
  const box = document.getElementById("summaryStats");
  if (!box) return;
  box.innerHTML = `
    <div class="stat-card">
      <div class="stat-label">Total Candidates</div>
      <div class="stat-value">${summary.total_candidates}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Average Match Score</div>
      <div class="stat-value accent">${summary.average_score}%</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Top Candidate</div>
      <div class="stat-value" style="font-size:1.2rem;">${escapeHtml(summary.top_candidate || "—")}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Strong Matches</div>
      <div class="stat-value signal">${summary.strong_matches}</div>
    </div>
  `;
}

function recommendationTagClass(rec) {
  switch (rec) {
    case "Strong Match": return "tag-strong";
    case "Good Match": return "tag-good";
    case "Moderate Match": return "tag-moderate";
    default: return "tag-low";
  }
}

function renderTable(candidates) {
  const tbody = document.getElementById("rankTableBody");
  tbody.innerHTML = "";

  candidates.forEach((c) => {
    const row = document.createElement("tr");
    row.setAttribute("data-rank", c.rank);
    row.innerHTML = `
      <td><span class="rank-pill">#${c.rank}</span></td>
      <td>${escapeHtml(c.candidate_name)}</td>
      <td>
        <div class="score-cell">
          <span class="score-value">${c.final_score}%</span>
          <div class="score-bar-track"><div class="score-bar-fill" style="width:${c.final_score}%"></div></div>
        </div>
      </td>
      <td><span class="tag ${recommendationTagClass(c.recommendation)}">${c.recommendation}</span></td>
    `;
    tbody.appendChild(row);
  });
}

function setupModal(candidates) {
  const overlay = document.getElementById("detailModal");
  const closeBtn = document.getElementById("closeModal");
  const content = document.getElementById("modalContent");

  document.querySelectorAll("#rankTableBody tr").forEach((row) => {
    row.addEventListener("click", () => {
      const rank = parseInt(row.getAttribute("data-rank"), 10);
      const candidate = candidates.find((c) => c.rank === rank);
      if (!candidate) return;
      content.innerHTML = buildCandidateDetailHtml(candidate);
      overlay.classList.remove("hidden");
    });
  });

  closeBtn.addEventListener("click", () => overlay.classList.add("hidden"));
  overlay.addEventListener("click", (e) => {
    if (e.target === overlay) overlay.classList.add("hidden");
  });
}

function buildCandidateDetailHtml(c) {
  const matchedChips = c.matched_skills.length
    ? c.matched_skills.map((s) => `<span class="skill-chip matched">✓ ${escapeHtml(s)}</span>`).join("")
    : `<span style="color: var(--text-muted); font-size:0.85rem;">None matched</span>`;

  const missingChips = c.missing_skills.length
    ? c.missing_skills.map((s) => `<span class="skill-chip missing">✕ ${escapeHtml(s)}</span>`).join("")
    : `<span style="color: var(--text-muted); font-size:0.85rem;">No gaps — all required skills present</span>`;

  return `
    <span class="badge"><span class="dot"></span> Rank #${c.rank}</span>
    <h2 style="font-family: var(--font-display); margin: 16px 0 4px;">${escapeHtml(c.candidate_name)}</h2>
    <p style="color: var(--text-muted); font-size: 0.85rem; margin: 0 0 20px;">${escapeHtml(c.filename)}</p>

    <div style="display:flex; align-items:center; gap: 16px; margin-bottom: 24px;">
      <div class="stat-value accent" style="font-size: 2.2rem;">${c.final_score}%</div>
      <span class="tag ${recommendationTagClass(c.recommendation)}">${c.recommendation}</span>
    </div>

    <div class="card" style="padding: 18px; margin-bottom: 20px;">
      <div class="breakdown-row">
        <span>Text Similarity Score (TF-IDF + Cosine)</span>
        <span class="breakdown-value">${c.text_similarity_score}%</span>
      </div>
      <div class="breakdown-row">
        <span>Skill Match Score</span>
        <span class="breakdown-value">${c.skill_match_score}%</span>
      </div>
      <div class="breakdown-row">
        <span>Weighting (Text × ${Math.round(c.score_breakdown.text_similarity_weight * 100)}% + Skills × ${Math.round(c.score_breakdown.skill_match_weight * 100)}%)</span>
        <span class="breakdown-value">${c.score_breakdown.text_similarity_contribution} + ${c.score_breakdown.skill_match_contribution} = ${c.final_score}</span>
      </div>
    </div>

    <label class="field-label">Matched Skills</label>
    <div class="skill-list">${matchedChips}</div>

    <label class="field-label" style="margin-top:20px;">Missing Skills</label>
    <div class="skill-list">${missingChips}</div>
  `;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.innerText = str == null ? "" : String(str);
  return div.innerHTML;
}

/* ---------------------------- Init ---------------------------- */

document.addEventListener("DOMContentLoaded", () => {
  initScreeningPage();
  initResultsPage();
});
