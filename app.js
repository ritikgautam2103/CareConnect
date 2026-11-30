/**
 * CareConnect Frontend Application
 * Connects to Python/FastAPI backend via relative /api endpoints.
 */

const state = {
  lang: "en",
  userLat: null,
  userLon: null,
  lastRankedDoctors: [],
  lastRecommendation: null,
  lastAnalysis: null,
  authRole: "patient",
  authMode: "login",
  currentUser: null,
  authToken: localStorage.getItem("cc_auth_token") || null,
};

// --- Initialization ---
document.addEventListener("DOMContentLoaded", () => {
  initLanguage();
  bindEvents();
  setDefaultBookingDate();
  selectAuthRole("patient");
  restoreAuthSession();
});

function setDefaultBookingDate() {
  const dateEl = document.getElementById("bookDate");
  if (dateEl) {
    const today = new Date();
    dateEl.value = today.toISOString().split("T")[0];
  }
}

function bindEvents() {
  document.getElementById("searchForm").addEventListener("submit", (e) => {
    e.preventDefault();
    runAnalyzeAndRank();
  });

  // ChatGPT/Gemini-like Enter to submit & auto-resize textarea
  const symEl = document.getElementById("symptomsInput");
  symEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      runAnalyzeAndRank();
    }
  });
  symEl.addEventListener("input", () => {
    symEl.style.height = "auto";
    symEl.style.height = Math.min(160, Math.max(60, symEl.scrollHeight)) + "px";
  });

  document.getElementById("sortSelect").addEventListener("change", () => {
    runAnalyzeAndRank();
  });

  document.getElementById("strictBudgetCheck").addEventListener("change", () => {
    runAnalyzeAndRank();
  });

  // Simple search filters: Specialization, Fees, City
  document.getElementById("searchSpecialtyFilter").addEventListener("change", () => {
    runAnalyzeAndRank();
  });

  document.getElementById("searchFeeFilter").addEventListener("change", () => {
    runAnalyzeAndRank();
  });

  document.getElementById("searchCityFilter").addEventListener("change", (e) => {
    const cityVal = e.target.value;
    if (cityVal !== "all") {
      const addrEl = document.getElementById("addressInput");
      if (!addrEl.value.toLowerCase().includes(cityVal.toLowerCase())) {
        addrEl.value = cityVal === "Delhi" ? "New Delhi" : cityVal;
        state.userLat = null;
        state.userLon = null;
        document.getElementById("gpsStatus").textContent = "";
      }
    }
    runAnalyzeAndRank();
  });

  document.getElementById("addressInput").addEventListener("input", () => {
    // Clear GPS coordinates if user manually edits address
    state.userLat = null;
    state.userLon = null;
    document.getElementById("gpsStatus").textContent = "";
  });

  document.getElementById("browseSearchInput").addEventListener("input", loadBrowseDoctors);
  document.getElementById("browseSpecialtyFilter").addEventListener("change", loadBrowseDoctors);
  document.getElementById("browseCityFilter").addEventListener("change", loadBrowseDoctors);
  document.getElementById("browseFeeFilter").addEventListener("change", loadBrowseDoctors);

  document.getElementById("authForm").addEventListener("submit", handleAuthSubmit);
  document.getElementById("doctorJoinForm").addEventListener("submit", handleDoctorJoin);
  document.getElementById("reviewForm").addEventListener("submit", handleReviewSubmit);
  document.getElementById("bookForm").addEventListener("submit", handleBookingSubmit);
}

// ===================================================
// ROLE-BASED AUTHENTICATION & ACCESS CONTROL
// ===================================================

const ROLE_META = {
  patient: {
    title: "Patient Login",
    regTitle: "Create Patient Account",
    hint: "Enter the AI symptom search & nearby doctor ranking page.",
    demoEmail: "patient@careconnect.in",
    demoPass: "patient123",
    btnText: "Sign In as Patient →",
    regBtnText: "Create Patient Account →",
  },
  doctor: {
    title: "Doctor Login",
    regTitle: "Create Doctor Account",
    hint: "Access both AI doctor search AND Doctor Join / profile registration.",
    demoEmail: "doctor@careconnect.in",
    demoPass: "doctor123",
    btnText: "Sign In as Doctor →",
    regBtnText: "Create Doctor Account →",
  },
  admin: {
    title: "Official Admin Login",
    regTitle: "Official Admin Sign Up",
    hint: "Restricted to CareConnect officials. Requires the Official Admin Security Code.",
    demoEmail: "",
    demoPass: "",
    btnText: "Sign In as Official Admin →",
    regBtnText: "Create Official Admin Account →",
  },
};

function selectAuthRole(role) {
  state.authRole = role;
  document.querySelectorAll(".role-tab").forEach((t) => {
    t.classList.toggle("active", t.dataset.role === role);
  });

  const meta = ROLE_META[role];
  const toggleWrap = document.getElementById("authModeToggleWrap");
  const adminCodeGroup = document.getElementById("adminCodeGroup");
  const adminCodeInput = document.getElementById("authAdminCode");

  // Allow both Sign In & Sign Up for all roles, but gate Admin with Official Admin Security Code
  toggleWrap.style.display = "flex";
  const isAdmin = role === "admin";
  adminCodeGroup.style.display = isAdmin ? "block" : "none";
  adminCodeInput.required = isAdmin;
  adminCodeInput.value = "";

  document.getElementById("authRoleHint").textContent = meta.hint;

  if (state.authMode === "login" && !isAdmin) {
    document.getElementById("authEmail").value = meta.demoEmail;
    document.getElementById("authPassword").value = meta.demoPass;
  } else {
    document.getElementById("authEmail").value = "";
    document.getElementById("authPassword").value = "";
  }

  document.getElementById("authErrorBox").style.display = "none";
  updateAuthFormTexts();
}

function setAuthMode(mode) {
  state.authMode = mode;
  document.getElementById("btnModeLogin").classList.toggle("active", mode === "login");
  document.getElementById("btnModeRegister").classList.toggle("active", mode === "register");
  document.getElementById("registerFields").style.display = mode === "register" ? "block" : "none";
  document.getElementById("authFullName").required = mode === "register";
  document.getElementById("authErrorBox").style.display = "none";
  document.getElementById("authAdminCode").value = "";

  if (mode === "register" || state.authRole === "admin") {
    document.getElementById("authEmail").value = "";
    document.getElementById("authPassword").value = "";
  } else {
    const meta = ROLE_META[state.authRole];
    document.getElementById("authEmail").value = meta.demoEmail;
    document.getElementById("authPassword").value = meta.demoPass;
  }
  updateAuthFormTexts();
}

function updateAuthFormTexts() {
  const meta = ROLE_META[state.authRole];
  const isReg = state.authMode === "register";
  document.getElementById("authFormTitle").textContent = isReg ? meta.regTitle : meta.title;
  document.getElementById("authSubmitBtn").textContent = isReg ? meta.regBtnText : meta.btnText;
}

async function quickDemoLogin(role) {
  if (role === "admin") return; // Public quick login disabled for Admin
  selectAuthRole(role);
  setAuthMode("login");
  const meta = ROLE_META[role];
  document.getElementById("authEmail").value = meta.demoEmail;
  document.getElementById("authPassword").value = meta.demoPass;
  await submitAuth(meta.demoEmail, meta.demoPass, role, "login", "");
}

async function handleAuthSubmit(e) {
  e.preventDefault();
  const email = document.getElementById("authEmail").value.trim();
  const password = document.getElementById("authPassword").value;
  const adminCode = document.getElementById("authAdminCode").value.trim();
  await submitAuth(email, password, state.authRole, state.authMode, adminCode);
}

async function submitAuth(email, password, role, mode, adminCode = "") {
  const errBox = document.getElementById("authErrorBox");
  errBox.style.display = "none";

  const isReg = mode === "register";
  const endpoint = isReg ? "/api/auth/register" : "/api/auth/login";
  const payload = isReg
    ? {
        full_name: document.getElementById("authFullName").value.trim(),
        phone: document.getElementById("authPhone").value.trim(),
        email,
        password,
        role,
        admin_code: role === "admin" ? adminCode : null,
      }
    : {
        email,
        password,
        role,
        admin_code: role === "admin" ? adminCode : null,
      };

  try {
    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      errBox.textContent = data.detail || "Authentication failed.";
      errBox.style.display = "block";
      return;
    }

    state.authToken = data.token;
    localStorage.setItem("cc_auth_token", data.token);
    enterAppWithUser(data.user);
    showToast(`Welcome, ${data.user.full_name} (${data.user.role.toUpperCase()})`);
  } catch (err) {
    errBox.textContent = "Could not connect to authentication server.";
    errBox.style.display = "block";
  }
}

async function restoreAuthSession() {
  if (!state.authToken) {
    showLoginPage();
    return;
  }
  try {
    const res = await fetch("/api/auth/me", {
      headers: { Authorization: `Bearer ${state.authToken}` },
    });
    if (!res.ok) {
      localStorage.removeItem("cc_auth_token");
      state.authToken = null;
      showLoginPage();
      return;
    }
    const data = await res.json();
    enterAppWithUser(data.user);
  } catch {
    showLoginPage();
  }
}

function showLoginPage() {
  document.getElementById("loginPage").style.display = "flex";
  document.getElementById("mainAppShell").style.display = "none";
}

function enterAppWithUser(user) {
  state.currentUser = user;
  document.getElementById("loginPage").style.display = "none";
  document.getElementById("mainAppShell").style.display = "block";

  // Update Taskbar User Pill
  const roleTag = document.getElementById("userRoleTag");
  roleTag.textContent = user.role;
  roleTag.className = `user-role-tag role-${user.role}`;
  document.getElementById("userNameLbl").textContent = user.full_name;

  // Apply role-based navigation visibility
  const joinBtn = document.getElementById("navJoinBtn");
  const adminBtn = document.getElementById("navAdminBtn");
  joinBtn.style.display = user.role === "doctor" || user.role === "admin" ? "inline-flex" : "none";
  adminBtn.style.display = user.role === "admin" ? "inline-flex" : "none";

  // Pre-fill doctor/patient name convenience
  if (user.role === "doctor" && document.getElementById("docName") && !document.getElementById("docName").value) {
    document.getElementById("docName").value = user.full_name;
  }

  // Enter main search page by default (and load data)
  switchView("find");
  runAnalyzeAndRank();
  loadBrowseDoctors();
}

function logoutUser() {
  state.authToken = null;
  state.currentUser = null;
  localStorage.removeItem("cc_auth_token");
  showLoginPage();
  showToast("Signed out successfully");
}

// --- Navigation (with role access guard) ---
function switchView(viewName) {
  const role = state.currentUser ? state.currentUser.role : "patient";
  if (viewName === "join" && role !== "doctor" && role !== "admin") {
    showToast("Doctor Join page is available for Doctor or Admin accounts.");
    return;
  }
  if (viewName === "admin" && role !== "admin") {
    showToast("Admin Console requires an Admin account.");
    return;
  }

  document.querySelectorAll(".view-section").forEach((el) => el.classList.remove("active"));
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });

  const target = document.getElementById(`view-${viewName}`);
  if (target) target.classList.add("active");

  const hero = document.getElementById("heroSection");
  hero.style.display = viewName === "find" ? "block" : "none";

  if (viewName === "browse") {
    loadBrowseDoctors();
  } else if (viewName === "admin") {
    loadAdminOverview();
  }
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// --- Multilingual (i18n) ---
function initLanguage() {
  const langSelect = document.getElementById("langSelect");
  langSelect.addEventListener("change", (e) => {
    applyLanguage(e.target.value);
  });
  applyLanguage("en");
}

function applyLanguage(langCode) {
  state.lang = langCode;
  const dict = window.CARECONNECT_I18N[langCode] || window.CARECONNECT_I18N.en;

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });

  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const key = el.getAttribute("data-i18n-placeholder");
    if (dict[key]) el.setAttribute("placeholder", dict[key]);
  });
}

// --- Quick Symptom Chips, Specialty Tiles & GPS ---
function applyQuickQuery(text) {
  document.querySelectorAll(".spec-tile").forEach((t) => t.classList.remove("active"));
  document.getElementById("searchSpecialtyFilter").value = "all";
  document.getElementById("symptomsInput").value = text;
  runAnalyzeAndRank();
}

function quickPickSpecialty(specialtyVal, sampleSymptoms, btnEl) {
  document.querySelectorAll(".spec-tile").forEach((t) => t.classList.remove("active"));
  if (btnEl) btnEl.classList.add("active");
  document.getElementById("searchSpecialtyFilter").value = specialtyVal;
  document.getElementById("symptomsInput").value = sampleSymptoms;
  runAnalyzeAndRank();
}

function startVoicePrompt() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const micBtn = document.getElementById("voiceMicBtn");
  if (!SpeechRecognition) {
    showToast("Voice input is not supported in this browser — please type your symptoms.");
    return;
  }

  const recognition = new SpeechRecognition();
  const langMap = { en: "en-IN", hi: "hi-IN", bn: "bn-IN", ta: "ta-IN", mr: "mr-IN", te: "te-IN" };
  recognition.lang = langMap[state.lang] || "en-IN";
  recognition.interimResults = false;

  micBtn.classList.add("listening");
  showToast("Listening... Speak your symptoms clearly");

  recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    document.getElementById("symptomsInput").value = transcript;
    micBtn.classList.remove("listening");
    runAnalyzeAndRank();
  };

  recognition.onerror = () => {
    micBtn.classList.remove("listening");
    showToast("Could not capture audio. Please type your symptoms.");
  };

  recognition.onend = () => {
    micBtn.classList.remove("listening");
  };

  recognition.start();
}

function showToast(message) {
  const container = document.getElementById("toastContainer");
  if (!container) return;
  const el = document.createElement("div");
  el.className = "toast-item";
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.remove();
  }, 3400);
}

function showLoadingSkeletons() {
  const container = document.getElementById("rankedDoctorsList");
  if (!container) return;
  container.innerHTML = [1, 2, 3]
    .map(
      () => `
      <div class="skeleton-card">
        <div class="skeleton-line" style="width: 45%; height: 18px;"></div>
        <div class="skeleton-line" style="width: 70%;"></div>
        <div class="skeleton-line" style="width: 90%; height: 42px;"></div>
      </div>
    `
    )
    .join("");
}

function detectLocation() {
  const statusEl = document.getElementById("gpsStatus");
  if (!navigator.geolocation) {
    statusEl.textContent = "Geolocation not supported by browser; enter city/pincode.";
    return;
  }
  statusEl.textContent = "Detecting GPS coordinates...";
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      state.userLat = pos.coords.latitude;
      state.userLon = pos.coords.longitude;
      document.getElementById("addressInput").value = `GPS (${state.userLat.toFixed(3)}, ${state.userLon.toFixed(3)})`;
      statusEl.textContent = "Live GPS location active ✓";
      runAnalyzeAndRank();
    },
    () => {
      statusEl.textContent = "Location permission denied; using entered address.";
    },
    { timeout: 6000 }
  );
}

// --- Search Filters Reset ---
function resetSearchFilters() {
  document.querySelectorAll(".spec-tile").forEach((t) => t.classList.remove("active"));
  document.getElementById("searchSpecialtyFilter").value = "all";
  document.getElementById("searchFeeFilter").value = "all";
  document.getElementById("searchCityFilter").value = "all";
  document.getElementById("strictBudgetCheck").checked = true;
  showToast("Search filters reset");
  runAnalyzeAndRank();
}

// --- Core AI Analyze & Rank ---
async function runAnalyzeAndRank() {
  const query = document.getElementById("symptomsInput").value.trim();
  const address = document.getElementById("addressInput").value.trim();
  const specialtyFilter = document.getElementById("searchSpecialtyFilter").value;
  const feeRange = document.getElementById("searchFeeFilter").value;
  const cityFilter = document.getElementById("searchCityFilter").value;
  const strictBudget = document.getElementById("strictBudgetCheck").checked;
  const sortBy = document.getElementById("sortSelect").value;

  let minFee = null;
  let maxFee = null;
  if (feeRange !== "all") {
    const [fMin, fMax] = feeRange.split("-").map((n) => parseInt(n, 10));
    if (fMin > 0) minFee = fMin;
    if (fMax > 0 && fMax < 99999) maxFee = fMax;
  }

  const btn = document.getElementById("analyzeBtn");
  btn.disabled = true;
  btn.style.opacity = "0.75";
  showLoadingSkeletons();

  try {
    const res = await fetch("/api/analyze-and-rank", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        address,
        lat: state.userLat,
        lon: state.userLon,
        min_fee: minFee,
        max_fee: maxFee,
        specialty_filter: specialtyFilter,
        city_filter: cityFilter,
        strict_budget: strictBudget,
        sort_by: sortBy,
        language: state.lang,
      }),
    });

    if (!res.ok) throw new Error("Failed to analyze symptoms");
    const data = await res.json();

    state.lastAnalysis = data.analysis;
    state.lastRankedDoctors = data.ranking.doctors;
    state.lastRecommendation = data.ranking.recommendation;

    renderAiAnalysis(data.analysis);
    renderWhomToChoose(data.ranking.recommendation, data.resolved_location, data.ranking.doctors);
    renderRankedDoctors(data.ranking.doctors, data.ranking.recommendation);
  } catch (err) {
    console.error(err);
    document.getElementById("rankedDoctorsList").innerHTML = `
      <div class="panel-card">Unable to reach CareConnect AI backend right now. Please try again.</div>
    `;
  } finally {
    btn.disabled = false;
    btn.style.opacity = "1";
  }
}

function renderAiAnalysis(analysis) {
  document.getElementById("aiPrimarySpecialty").textContent = analysis.primary_specialty;
  document.getElementById("aiCategoryLabel").textContent = analysis.category_label;

  const chancesHtml = (analysis.condition_chances || [])
    .map(
      (c) => `
      <div class="chance-item">
        <div class="chance-head">
          <span>${escapeHtml(c.name)}</span>
          <span class="chance-pct">${c.probability}%</span>
        </div>
        <div class="progress-track">
          <div class="progress-fill" style="width: ${c.probability}%"></div>
        </div>
        <small style="color: #64748b; font-size: 0.76rem;">${escapeHtml(c.note || "")}</small>
      </div>
    `
    )
    .join("");
  document.getElementById("aiChancesList").innerHTML = chancesHtml;

  const testsHtml = (analysis.suggested_tests || [])
    .map((t) => `<span class="test-tag">🧪 ${escapeHtml(t)}</span>`)
    .join("");
  document.getElementById("aiTestsList").innerHTML = testsHtml;

  document.getElementById("aiUrgencyBox").textContent = analysis.urgency || "Routine";

  const redFlagEl = document.getElementById("aiRedFlagBox");
  if (analysis.red_flag_alert) {
    redFlagEl.style.display = "block";
    redFlagEl.textContent = "⚠️ " + analysis.red_flag_alert;
  } else {
    redFlagEl.style.display = "none";
  }
}

function renderWhomToChoose(rec, resolvedLoc, doctors) {
  const locText = resolvedLoc ? `Showing distances from: ${resolvedLoc.label}` : "";
  document.getElementById("resolvedLocNote").textContent = locText;

  // Format simple markdown **bold** safely
  const formatted = escapeHtml(rec.summary || "").replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  document.getElementById("whomSummaryText").innerHTML = formatted;

  const picksRow = document.getElementById("whomPicksRow");
  if (!picksRow || !doctors || doctors.length === 0) {
    if (picksRow) picksRow.innerHTML = "";
    return;
  }

  const byId = {};
  doctors.forEach((d) => {
    byId[d.id] = d;
  });

  const miniCards = [];
  if (rec.top_pick_id && byId[rec.top_pick_id]) {
    const d = byId[rec.top_pick_id];
    miniCards.push({
      id: d.id,
      tag: "🏆 Best Overall",
      name: d.name,
      meta: `${d.ai_score}/100 Score • ₹${d.fees}`,
    });
  }
  if (rec.nearest_pick_id && byId[rec.nearest_pick_id]) {
    const d = byId[rec.nearest_pick_id];
    miniCards.push({
      id: d.id,
      tag: "📍 Nearest Visit",
      name: d.name,
      meta: `${d.distance_km} km • ${d.locality}`,
    });
  }
  if (rec.budget_pick_id && byId[rec.budget_pick_id]) {
    const d = byId[rec.budget_pick_id];
    miniCards.push({
      id: d.id,
      tag: "💚 Most Affordable",
      name: d.name,
      meta: `₹${d.fees} Fee • ★ ${d.rating}`,
    });
  }

  picksRow.innerHTML = miniCards
    .map(
      (c) => `
      <div class="whom-mini-card" onclick="scrollToDoctor(${c.id})">
        <span class="whom-mini-tag">${c.tag}</span>
        <span class="whom-mini-name">${escapeHtml(c.name)}</span>
        <span class="whom-mini-meta">${escapeHtml(c.meta)}</span>
      </div>
    `
    )
    .join("");
}

function scrollToDoctor(docId) {
  const card = document.getElementById(`doc-card-${docId}`);
  if (card) {
    card.scrollIntoView({ behavior: "smooth", block: "center" });
    card.style.boxShadow = "0 0 0 3px rgba(13, 148, 136, 0.35)";
    setTimeout(() => {
      card.style.boxShadow = "";
    }, 1500);
  }
}

function getInitials(name) {
  const cleaned = String(name || "")
    .replace(/^Dr\.?\s+/i, "")
    .trim();
  const parts = cleaned.split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  return cleaned.slice(0, 2).toUpperCase() || "DR";
}

function renderScoreRing(score) {
  const radius = 24;
  const circ = 2 * Math.PI * radius;
  const pct = Math.min(100, Math.max(0, Number(score) || 0));
  const offset = circ - (pct / 100) * circ;
  return `
    <div class="score-ring-box" title="CareConnect AI Match Score: ${pct}/100">
      <svg class="score-ring-svg" viewBox="0 0 60 60">
        <defs>
          <linearGradient id="scoreGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#0a58ca" />
            <stop offset="100%" stop-color="#10b981" />
          </linearGradient>
        </defs>
        <circle class="score-ring-bg" cx="30" cy="30" r="${radius}"></circle>
        <circle class="score-ring-fg" cx="30" cy="30" r="${radius}" stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${offset.toFixed(1)}"></circle>
        <text class="score-ring-text" x="30" y="34" text-anchor="middle">${Math.round(pct)}</text>
      </svg>
      <div class="ai-score-lbl">AI Score</div>
    </div>
  `;
}

function renderRankedDoctors(doctors, rec) {
  const container = document.getElementById("rankedDoctorsList");
  if (!doctors || doctors.length === 0) {
    container.innerHTML = `
      <div class="panel-card">
        <h4 style="margin:0 0 8px; color: var(--blue-dark);">No doctors matched these strict filters</h4>
        <p style="margin:0; color: var(--text-muted);">Try resetting filters or changing Specialization, Fees, or City.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = doctors
    .map((doc) => {
      const isTop = doc.id === rec.top_pick_id;
      const isNearest = doc.id === rec.nearest_pick_id;
      const isBudget = doc.id === rec.budget_pick_id;

      let badges = "";
      if (isTop) badges += `<span class="badge badge-best">🏆 Best Overall AI Pick</span>`;
      if (isNearest) badges += `<span class="badge badge-near">📍 Nearest Specialist</span>`;
      if (isBudget) badges += `<span class="badge badge-budget">💚 Most Affordable</span>`;
      if (!doc.verified) badges += `<span class="badge" style="background:#fef3c7; color:#92400e;">⏳ Pending Verification</span>`;

      const bd = doc.score_breakdown || {};

      return `
        <article id="doc-card-${doc.id}" class="doctor-card ${isTop ? "top-pick" : ""}">
          <div class="doc-header">
            <div class="doc-identity">
              <div class="doc-avatar-wrap">
                <div class="doc-avatar">${getInitials(doc.name)}</div>
                ${doc.verified ? '<span class="verified-dot" title="Verified Real Doctor">✓</span>' : '<span class="verified-dot" style="background:#d97706;" title="Pending Official Verification">⏳</span>'}
                <span class="rank-pill">Rank #${doc.rank}</span>
              </div>
              <div>
                <div class="doc-title-row">
                  <h4 class="doc-name">${escapeHtml(doc.name)}</h4>
                  ${badges}
                </div>
                <div class="doc-qual">${escapeHtml(doc.qualification)}</div>
                <div class="doc-spec">${escapeHtml(doc.specialty)} • Speaks: ${escapeHtml(doc.languages)}</div>
              </div>
            </div>

            ${renderScoreRing(doc.ai_score)}
          </div>

          <div class="doc-metrics">
            <div class="metric-item">
              <span>Experience</span>
              <strong>${doc.experience_years} Years</strong>
            </div>
            <div class="metric-item">
              <span>Patients Treated</span>
              <strong>${Number(doc.patients_treated).toLocaleString("en-IN")}+</strong>
            </div>
            <div class="metric-item">
              <span>Public Reviews</span>
              <strong>★ ${doc.rating} (${doc.review_count})</strong>
            </div>
            <div class="metric-item metric-fee">
              <span>Consultation Fee</span>
              <strong>₹${doc.fees} ${doc.within_budget ? "✓" : ""}</strong>
            </div>
            <div class="metric-item">
              <span>Distance</span>
              <strong>${doc.distance_km} km away</strong>
            </div>
          </div>

          <div class="doc-details-row">
            <div>🏥 <strong>${escapeHtml(doc.clinic_name)}</strong> — ${escapeHtml(doc.address)}</div>
            <div>🕒 <strong>Availability:</strong> ${escapeHtml(doc.availability)} &nbsp;|&nbsp; 📞 ${escapeHtml(doc.phone)}</div>
          </div>

          <div class="doc-diseases">
            <strong>Treats / Specializes in:</strong> ${escapeHtml(doc.specialized_diseases)}
          </div>

          <div id="bd-${doc.id}" class="breakdown-panel">
            <div style="font-size:0.82rem; font-weight:700; color:var(--blue-dark); margin-bottom:8px;">
              Transparent Ranking Breakdown
            </div>
            <div class="breakdown-grid">
              ${renderBreakdownBar("Disease & Specialty Match", bd.specialty_match || 0)}
              ${renderBreakdownBar("Distance Proximity", bd.proximity || 0)}
              ${renderBreakdownBar("Experience & Volume", bd.experience_and_patients || 0)}
              ${renderBreakdownBar("Public Trust & Reviews", bd.public_reviews || 0)}
              ${renderBreakdownBar("Fee Affordability", bd.fee_affordability || 0)}
            </div>
          </div>

          <div class="doc-actions">
            <button class="btn-green" onclick="openBookModal(${doc.id})">Book Consultation (₹${doc.fees})</button>
            <button class="btn-secondary" onclick="openProfileModal(${doc.id})">Profile &amp; Reviews (${doc.review_count})</button>
            <button class="btn-secondary" onclick="toggleBreakdown(${doc.id})">Why Ranked #${doc.rank}?</button>
          </div>
        </article>
      `;
    })
    .join("");
}

function renderBreakdownBar(label, pct) {
  return `
    <div class="bd-item">
      <label><span>${label}</span><span>${pct}%</span></label>
      <div class="progress-track">
        <div class="progress-fill" style="width:${pct}%"></div>
      </div>
    </div>
  `;
}

function toggleBreakdown(docId) {
  const el = document.getElementById(`bd-${docId}`);
  if (el) el.classList.toggle("open");
}

// --- Browse All Doctors ---
async function loadBrowseDoctors() {
  const search = document.getElementById("browseSearchInput").value.trim();
  const specialty = document.getElementById("browseSpecialtyFilter").value;
  const city = document.getElementById("browseCityFilter").value;
  const feeRange = document.getElementById("browseFeeFilter").value;

  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (specialty !== "all") params.set("specialty", specialty);
  if (city !== "all") params.set("city", city);
  if (feeRange !== "all") {
    const [fMin, fMax] = feeRange.split("-");
    if (parseInt(fMin, 10) > 0) params.set("min_fee", fMin);
    if (parseInt(fMax, 10) < 99999) params.set("max_fee", fMax);
  }

  try {
    const res = await fetch(`/api/doctors?${params.toString()}`);
    const data = await res.json();
    const grid = document.getElementById("browseDoctorsGrid");

    if (!data.doctors || data.doctors.length === 0) {
      grid.innerHTML = `<div class="panel-card">No doctors found matching these filters.</div>`;
      return;
    }

    grid.innerHTML = data.doctors
      .map(
        (doc) => `
        <div class="panel-card" style="display:flex; flex-direction:column; justify-content:space-between;">
          <div>
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px;">
              <h4 style="margin:0; color:var(--blue-dark);">${escapeHtml(doc.name)}</h4>
              <span class="badge badge-best">★ ${doc.rating}</span>
            </div>
            <div class="doc-qual">${escapeHtml(doc.qualification)}</div>
            <div style="font-size:0.84rem; color:var(--green-heal); font-weight:700; margin-bottom:8px;">
              ${escapeHtml(doc.specialty)}
            </div>
            <div style="font-size:0.85rem; color:var(--text-muted); margin-bottom:8px;">
              <strong>Exp:</strong> ${doc.experience_years} yrs • <strong>Treated:</strong> ${Number(doc.patients_treated).toLocaleString("en-IN")}+ • <strong>Fee:</strong> ₹${doc.fees}
            </div>
            <div style="font-size:0.83rem; color:var(--text-muted); margin-bottom:8px;">
              📍 ${escapeHtml(doc.clinic_name)}, ${escapeHtml(doc.locality)}, ${escapeHtml(doc.city)}
            </div>
            <div style="font-size:0.81rem; color:var(--text-light);">
              <strong>Treats:</strong> ${escapeHtml(doc.specialized_diseases)}
            </div>
          </div>
          <div class="doc-actions" style="margin-top:14px;">
            <button class="btn-green" onclick="openBookModal(${doc.id})">Book (₹${doc.fees})</button>
            <button class="btn-secondary" onclick="openProfileModal(${doc.id})">Reviews (${doc.review_count})</button>
          </div>
        </div>
      `
      )
      .join("");
  } catch (err) {
    console.error(err);
  }
}

// --- Doctor Onboarding (Join CareConnect) ---
async function handleDoctorJoin(e) {
  e.preventDefault();
  const payload = {
    name: document.getElementById("docName").value.trim(),
    phone: document.getElementById("docPhone").value.trim(),
    email: document.getElementById("docEmail").value.trim(),
    clinic_name: document.getElementById("docClinic").value.trim(),
    city: document.getElementById("docCity").value.trim(),
    locality: document.getElementById("docLocality").value.trim(),
    address: document.getElementById("docAddress").value.trim(),
    qualification: document.getElementById("docQual").value.trim(),
    experience_years: parseInt(document.getElementById("docExp").value, 10),
    patients_treated: parseInt(document.getElementById("docPatients").value, 10),
    languages: document.getElementById("docLanguages").value.trim(),
    specialty: document.getElementById("docSpecialty").value,
    fees: parseInt(document.getElementById("docFees").value, 10),
    specialized_diseases: document.getElementById("docDiseases").value.trim(),
    availability: document.getElementById("docAvailability").value.trim(),
  };

  try {
    const res = await fetch("/api/doctors", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${state.authToken || ""}`,
      },
      body: JSON.stringify(payload),
    });

    const data = await res.json();
    if (!res.ok) {
      alert(data.detail || "Please check all required fields.");
      return;
    }

    const banner = document.getElementById("joinSuccessBanner");
    banner.style.display = "block";
    banner.innerHTML = `
      ✅ <strong>${escapeHtml(data.doctor.name)}</strong>: ${escapeHtml(data.message)}
      <div style="margin-top:8px;">
        <button type="button" class="btn-secondary" onclick="testRegisteredDoctor('${escapeAttr(data.doctor.specialized_diseases)}', '${escapeAttr(data.doctor.locality + ', ' + data.doctor.city)}')">
          Search &amp; See Ranking Now →
        </button>
      </div>
    `;
    document.getElementById("doctorJoinForm").reset();
    loadBrowseDoctors();
  } catch (err) {
    console.error(err);
    alert("Could not register doctor profile.");
  }
}

function testRegisteredDoctor(diseases, loc) {
  document.getElementById("symptomsInput").value = diseases;
  document.getElementById("addressInput").value = loc;
  document.getElementById("searchSpecialtyFilter").value = "all";
  document.getElementById("searchFeeFilter").value = "all";
  document.getElementById("searchCityFilter").value = "all";
  switchView("find");
  runAnalyzeAndRank();
}

// --- Modals: Profile, Reviews & Booking ---
async function openProfileModal(docId) {
  try {
    const res = await fetch(`/api/doctors/${docId}`);
    if (!res.ok) return;
    const doc = await res.json();

    document.getElementById("modalDocName").textContent = doc.name;
    document.getElementById("reviewDocId").value = doc.id;

    const reviewsHtml =
      doc.reviews && doc.reviews.length > 0
        ? doc.reviews
            .map(
              (r) => `
            <div class="review-item">
              <div style="display:flex; justify-content:space-between;">
                <strong>${escapeHtml(r.patient_name)}</strong>
                <span style="color:#d97706; font-weight:700;">${"★".repeat(r.rating)}${"☆".repeat(5 - r.rating)}</span>
              </div>
              ${r.condition_treated ? `<small style="color:var(--green-heal); font-weight:600;">Condition: ${escapeHtml(r.condition_treated)}</small>` : ""}
              <p style="margin:4px 0 0; font-size:0.9rem; color:var(--text-muted);">${escapeHtml(r.comment)}</p>
            </div>
          `
            )
            .join("")
        : `<p style="color:var(--text-light); font-size:0.9rem;">No written reviews yet. Be the first patient to review ${escapeHtml(doc.name)}!</p>`;

    document.getElementById("modalDocBody").innerHTML = `
      <div style="background:#f8fbff; padding:14px; border-radius:12px; border:1px solid var(--blue-border); margin-bottom:14px;">
        <div style="font-weight:700; color:var(--blue-primary);">${escapeHtml(doc.qualification)}</div>
        <div style="font-size:0.9rem; color:var(--text-muted); margin:4px 0;">${escapeHtml(doc.specialty)}</div>
        <div style="font-size:0.88rem; margin-top:8px;">
          🏥 <strong>${escapeHtml(doc.clinic_name)}</strong> — ${escapeHtml(doc.address)}<br/>
          💰 Fee: <strong>₹${doc.fees}</strong> &nbsp;|&nbsp; ⏳ Exp: <strong>${doc.experience_years} yrs</strong> &nbsp;|&nbsp; 👥 Treated: <strong>${Number(doc.patients_treated).toLocaleString("en-IN")}+</strong><br/>
          ⭐ Public Rating: <strong>${doc.rating} / 5</strong> (${doc.review_count} reviews)<br/>
          🕒 ${escapeHtml(doc.availability)} &nbsp;|&nbsp; 📞 ${escapeHtml(doc.phone)}
        </div>
      </div>
      <h4 style="margin:0 0 8px; color:var(--blue-dark);">Patient Reviews</h4>
      <div>${reviewsHtml}</div>
    `;

    document.getElementById("profileModal").classList.add("open");
  } catch (err) {
    console.error(err);
  }
}

async function handleReviewSubmit(e) {
  e.preventDefault();
  const docId = document.getElementById("reviewDocId").value;
  const payload = {
    patient_name: document.getElementById("revPatientName").value.trim(),
    rating: parseInt(document.getElementById("revRating").value, 10),
    condition_treated: document.getElementById("revCondition").value.trim(),
    comment: document.getElementById("revComment").value.trim(),
  };

  try {
    const res = await fetch(`/api/doctors/${docId}/reviews`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      document.getElementById("reviewForm").reset();
      showToast("Review submitted! Doctor ranking updated.");
      await openProfileModal(docId);
      runAnalyzeAndRank();
      loadBrowseDoctors();
    }
  } catch (err) {
    console.error(err);
  }
}

async function openBookModal(docId) {
  try {
    const res = await fetch(`/api/doctors/${docId}`);
    if (!res.ok) return;
    const doc = await res.json();

    document.getElementById("bookDocId").value = doc.id;
    document.getElementById("bookDocInfo").textContent = `${doc.name} • ${doc.clinic_name} (${doc.locality}, ${doc.city}) • Fee: ₹${doc.fees}`;
    document.getElementById("bookSymptoms").value = document.getElementById("symptomsInput").value.trim();
    document.getElementById("bookConfirmation").style.display = "none";
    document.getElementById("bookModal").classList.add("open");
  } catch (err) {
    console.error(err);
  }
}

async function handleBookingSubmit(e) {
  e.preventDefault();
  const payload = {
    doctor_id: parseInt(document.getElementById("bookDocId").value, 10),
    patient_name: document.getElementById("bookPatientName").value.trim(),
    patient_phone: document.getElementById("bookPatientPhone").value.trim(),
    preferred_date: document.getElementById("bookDate").value,
    symptoms: document.getElementById("bookSymptoms").value.trim(),
  };

  try {
    const res = await fetch("/api/consultations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (res.ok) {
      const conf = document.getElementById("bookConfirmation");
      conf.style.display = "block";
      conf.innerHTML = `
        ✅ <strong>Appointment Confirmed!</strong> (Booking #CC-${data.booking_id})<br/>
        Doctor: ${escapeHtml(data.doctor_name)} at ${escapeHtml(data.clinic_name)}<br/>
        Address: ${escapeHtml(data.address)}<br/>
        Date: ${escapeHtml(data.preferred_date)} | Consultation Fee: ₹${data.fees}
      `;
      showToast(`Appointment confirmed with ${data.doctor_name}!`);
      document.getElementById("bookForm").reset();
      setDefaultBookingDate();
    }
  } catch (err) {
    console.error(err);
  }
}

function closeModal(modalId) {
  document.getElementById(modalId).classList.remove("open");
}

// Close modal on backdrop click
document.addEventListener("click", (e) => {
  if (e.target.classList.contains("modal-backdrop")) {
    e.target.classList.remove("open");
  }
});

// --- Helpers ---
function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function escapeAttr(str) {
  return escapeHtml(str).replace(/\n/g, " ");
}

// ===================================================
// ADMIN MANAGEMENT CONSOLE
// ===================================================

let adminCache = { doctors: [], reviews: [] };

async function loadAdminOverview() {
  if (!state.authToken) return;
  try {
    const res = await fetch("/api/admin/overview", {
      headers: { Authorization: `Bearer ${state.authToken}` },
    });
    if (!res.ok) return;
    const data = await res.json();
    adminCache = data;

    const s = data.stats;
    document.getElementById("adminKpiGrid").innerHTML = `
      <div class="admin-kpi-card"><span>Total Doctors</span><strong>${s.doctors_count}</strong></div>
      <div class="admin-kpi-card" style="border-color:#fcd34d; background:#fffbeb;"><span>Pending Verification</span><strong style="color:#92400e;">${s.pending_doctors_count || 0}</strong></div>
      <div class="admin-kpi-card"><span>Registered Users</span><strong>${s.users_count}</strong></div>
      <div class="admin-kpi-card"><span>Bookings</span><strong>${s.bookings_count}</strong></div>
      <div class="admin-kpi-card"><span>Patient Reviews</span><strong>${s.reviews_count}</strong></div>
    `;

    renderAdminDoctorsTable();
    renderAdminReviewsTable();

    document.getElementById("adminBookingsBody").innerHTML =
      data.consultations.length > 0
        ? data.consultations
            .map(
              (c) => `
            <tr>
              <td><strong>${escapeHtml(c.patient_name)}</strong><br/><small>${escapeHtml(c.patient_phone)}</small></td>
              <td>${escapeHtml(c.doctor_name || "#" + c.doctor_id)}</td>
              <td>${escapeHtml(c.preferred_date)}</td>
              <td>
                <select class="select-control" style="padding:4px 8px; font-size:0.78rem;" onchange="changeBookingStatus(${c.id}, this.value)">
                  <option value="Confirmed" ${c.status === "Confirmed" ? "selected" : ""}>Confirmed</option>
                  <option value="Completed" ${c.status === "Completed" ? "selected" : ""}>Completed</option>
                  <option value="Cancelled" ${c.status === "Cancelled" ? "selected" : ""}>Cancelled</option>
                </select>
              </td>
            </tr>
          `
            )
            .join("")
        : `<tr><td colspan="4" style="color:var(--text-light);">No consultation bookings yet.</td></tr>`;

    document.getElementById("adminUsersBody").innerHTML = data.users
      .map(
        (u) => `
        <tr>
          <td><strong>${escapeHtml(u.full_name)}</strong></td>
          <td>${escapeHtml(u.email)}</td>
          <td><span class="user-role-tag role-${u.role}">${escapeHtml(u.role)}</span></td>
        </tr>
      `
      )
      .join("");
  } catch (err) {
    console.error(err);
  }
}

function renderAdminDoctorsTable() {
  const filterEl = document.getElementById("adminDocFilter");
  const filterVal = filterEl ? filterEl.value : "all";
  let list = adminCache.doctors || [];

  if (filterVal === "pending") {
    list = list.filter((d) => !d.verified);
  } else if (filterVal === "verified") {
    list = list.filter((d) => !!d.verified);
  }

  document.getElementById("adminDocCount").textContent = list.length;
  document.getElementById("adminDoctorsBody").innerHTML =
    list.length > 0
      ? list
          .map(
            (d) => `
        <tr>
          <td>
            <strong>${escapeHtml(d.name)}</strong><br/>
            <small style="color:var(--text-muted);">${escapeHtml(d.clinic_name)}</small><br/>
            <small style="color:var(--text-light);">${escapeHtml(d.address)}</small>
          </td>
          <td>
            <div style="font-weight:600; color:var(--blue-dark);">${escapeHtml(d.qualification)}</div>
            <small>${d.experience_years} yrs exp • ${Number(d.patients_treated).toLocaleString("en-IN")}+ patients</small><br/>
            <small>📞 ${escapeHtml(d.phone)}${d.email ? " • " + escapeHtml(d.email) : ""}</small>
          </td>
          <td>${escapeHtml(d.specialty)}<br/><small style="color:var(--text-light);">${escapeHtml(d.locality)}, ${escapeHtml(d.city)}</small></td>
          <td>₹${d.fees}<br/><small>★ ${d.rating} (${d.review_count})</small></td>
          <td>${d.verified ? '<span class="badge badge-best">Verified ✓</span>' : '<span class="badge badge-budget">Pending Audit</span>'}</td>
          <td style="white-space:nowrap;">
            <button class="btn-xs btn-xs-verify" onclick="toggleVerifyDoctor(${d.id})">${d.verified ? "Mark Pending" : "Verify Real ✓"}</button>
            <button class="btn-xs btn-xs-danger" onclick="removeDoctor(${d.id}, '${escapeAttr(d.name)}')">Remove</button>
          </td>
        </tr>
      `
          )
          .join("")
      : `<tr><td colspan="6" style="color:var(--text-light);">No doctors in this filter.</td></tr>`;
}

function renderAdminReviewsTable() {
  const reviews = adminCache.reviews || [];
  document.getElementById("adminRevCount").textContent = reviews.length;
  document.getElementById("adminReviewsBody").innerHTML =
    reviews.length > 0
      ? reviews
          .map(
            (r) => `
        <tr>
          <td><strong>${escapeHtml(r.patient_name)}</strong></td>
          <td>${escapeHtml(r.doctor_name || "#" + r.doctor_id)}<br/><small style="color:var(--text-light);">${escapeHtml(r.doctor_specialty || "")}</small></td>
          <td style="color:#d97706; font-weight:700; white-space:nowrap;">${"★".repeat(r.rating)}${"☆".repeat(5 - r.rating)}</td>
          <td>${escapeHtml(r.condition_treated || "-")}</td>
          <td style="max-width:280px;">${escapeHtml(r.comment)}</td>
          <td>
            <button class="btn-xs btn-xs-danger" onclick="removeReview(${r.id})">Delete Review</button>
          </td>
        </tr>
      `
          )
          .join("")
      : `<tr><td colspan="6" style="color:var(--text-light);">No patient reviews to moderate.</td></tr>`;
}

async function removeReview(reviewId) {
  if (!confirm("Delete this patient review and recalculate doctor rating?")) return;
  const res = await fetch(`/api/admin/reviews/${reviewId}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${state.authToken}` },
  });
  if (res.ok) {
    showToast("Patient review removed and doctor rating recalculated.");
    loadAdminOverview();
    loadBrowseDoctors();
  }
}

async function toggleVerifyDoctor(docId) {
  const res = await fetch(`/api/admin/doctors/${docId}/verify`, {
    method: "PATCH",
    headers: { Authorization: `Bearer ${state.authToken}` },
  });
  if (res.ok) {
    showToast("Doctor verification status updated");
    loadAdminOverview();
  }
}

async function removeDoctor(docId, name) {
  if (!confirm(`Remove ${name} from CareConnect?`)) return;
  const res = await fetch(`/api/admin/doctors/${docId}`, {
    method: "DELETE",
    headers: { Authorization: `Bearer ${state.authToken}` },
  });
  if (res.ok) {
    showToast(`Removed ${name}`);
    loadAdminOverview();
    loadBrowseDoctors();
  }
}

async function changeBookingStatus(bookingId, status) {
  const res = await fetch(`/api/admin/consultations/${bookingId}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${state.authToken}`,
    },
    body: JSON.stringify({ status }),
  });
  if (res.ok) {
    showToast(`Booking #CC-${bookingId} marked as ${status}`);
  }
}
