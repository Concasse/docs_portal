/**
 * Document Playground - Frontend Application
 * Organized into API Client (HTTP) and UI Controller (DOM) modules.
 */

// === API Client Module ===
const ApiClient = (() => {
  "use strict";
  const BASE = "";
  const TIMEOUT_MS = 30000;

  async function request(url, options) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), TIMEOUT_MS);
    options.signal = controller.signal;

    try {
      const res = await fetch(url, options);
      clearTimeout(timeoutId);
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || "HTTP " + res.status);
      }
      return await res.json();
    } catch (e) {
      clearTimeout(timeoutId);
      if (e.name === "AbortError") {
        throw new Error("Request timed out. Please try again.");
      }
      if (e instanceof TypeError && e.message.includes("fetch")) {
        throw new Error("Cannot reach the server. Please check your connection.");
      }
      throw e;
    }
  }

  function analyzeDocument(file) {
    const fd = new FormData();
    fd.append("file", file);
    return request(BASE + "/analyze", { method: "POST", body: fd });
  }

  function compareDocuments(refFile, actFile) {
    const fd = new FormData();
    fd.append("reference", refFile);
    fd.append("actual", actFile);
    return request(BASE + "/compare", { method: "POST", body: fd });
  }

  function buildChatIndex(files, config) {
    const fd = new FormData();
    Array.from(files).forEach(f => fd.append("files", f));
    if (config.sessionId) fd.append("session_id", config.sessionId);
    fd.append("use_session_dirs", config.useSessionDirs ? "true" : "false");
    fd.append("chunk_size", String(config.chunkSize));
    fd.append("chunk_overlap", String(config.chunkOverlap));
    fd.append("k", String(config.k));
    return request(BASE + "/chat/index", { method: "POST", body: fd });
  }

  function queryChatbot(question, config) {
    const fd = new FormData();
    fd.append("question", question);
    fd.append("use_session_dirs", config.useSessionDirs ? "true" : "false");
    fd.append("k", String(config.k));
    if (config.useSessionDirs && config.sessionId) {
      fd.append("session_id", config.sessionId);
    }
    return request(BASE + "/chat/query", { method: "POST", body: fd });
  }

  return { analyzeDocument, compareDocuments, buildChatIndex, queryChatbot };
})();

// === UI Controller Module ===
const UIController = (() => {
  "use strict";
  let currentSession = null;

  function init() {
    bindTabs();
    bindAnalyze();
    bindCompare();
    bindChat();
  }

  // --- Utility ---
  function showLoading(btn) {
    btn.disabled = true;
    btn.dataset.originalText = btn.textContent;
    btn.textContent = "Processing…";
    btn.classList.add("loading");
  }

  function hideLoading(btn) {
    btn.disabled = false;
    btn.textContent = btn.dataset.originalText || btn.textContent;
    btn.classList.remove("loading");
  }

  function showError(message) {
    let banner = document.getElementById("error-banner");
    if (!banner) {
      banner = document.createElement("div");
      banner.id = "error-banner";
      banner.setAttribute("role", "alert");
      banner.setAttribute("aria-live", "assertive");
      banner.innerHTML = '<span class="error-msg"></span><button class="error-close" aria-label="Dismiss error">&times;</button>';
      banner.querySelector(".error-close").addEventListener("click", dismissError);
      document.querySelector("main").prepend(banner);
    }
    banner.querySelector(".error-msg").textContent = message;
    banner.classList.add("visible");
  }

  function dismissError() {
    const banner = document.getElementById("error-banner");
    if (banner) banner.classList.remove("visible");
  }

  function showSuccess(message) {
    let notif = document.getElementById("success-notif");
    if (!notif) {
      notif = document.createElement("div");
      notif.id = "success-notif";
      notif.setAttribute("role", "status");
      notif.setAttribute("aria-live", "polite");
      document.querySelector("main").prepend(notif);
    }
    notif.textContent = message;
    notif.classList.add("visible");
    setTimeout(() => notif.classList.remove("visible"), 3000);
  }

  // --- Tabs ---
  function bindTabs() {
    const tabs = document.querySelectorAll('[role="tab"]');
    const panels = document.querySelectorAll('[role="tabpanel"]');

    tabs.forEach(btn => {
      btn.addEventListener("click", () => activateTab(btn, tabs, panels));
      btn.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          activateTab(btn, tabs, panels);
        }
      });
    });
  }

  function activateTab(btn, tabs, panels) {
    tabs.forEach(b => {
      b.setAttribute("aria-selected", "false");
      b.classList.remove("active");
      b.tabIndex = -1;
    });
    panels.forEach(p => p.hidden = true);

    btn.setAttribute("aria-selected", "true");
    btn.classList.add("active");
    btn.tabIndex = 0;
    const panel = document.getElementById(btn.getAttribute("aria-controls"));
    if (panel) panel.hidden = false;
  }

  // --- Analyze ---
  function bindAnalyze() {
    const btn = document.getElementById("btn-analyze");
    btn.addEventListener("click", handleAnalyze);
  }

  async function handleAnalyze() {
    const btn = document.getElementById("btn-analyze");
    const file = document.getElementById("an-file").files[0];
    const out = document.getElementById("an-json");

    if (!file) { showError("Please upload a PDF file."); return; }

    showLoading(btn);
    try {
      const json = await ApiClient.analyzeDocument(file);
      out.textContent = JSON.stringify(json, null, 2);
      showSuccess("Analysis complete.");
    } catch (e) {
      showError(e.message || "Analysis failed.");
      out.textContent = "Error: " + e.message;
    } finally {
      hideLoading(btn);
    }
  }

  // --- Compare ---
  function bindCompare() {
    const btn = document.getElementById("btn-compare");
    btn.addEventListener("click", handleCompare);
  }

  async function handleCompare() {
    const btn = document.getElementById("btn-compare");
    const ref = document.getElementById("cmp-ref").files[0];
    const act = document.getElementById("cmp-act").files[0];
    const tbody = document.querySelector("#cmp-table tbody");

    if (!ref || !act) { showError("Upload both PDF files."); return; }

    showLoading(btn);
    try {
      const json = await ApiClient.compareDocuments(ref, act);
      const rows = json.rows || [];
      if (!rows.length) {
        tbody.innerHTML = '<tr><td colspan="2" class="muted center">No differences found.</td></tr>';
      } else {
        tbody.innerHTML = rows.map(r => {
          const page = r.page || r.Page || "";
          const chg = r.changes || r.Changes || "";
          return "<tr><td>" + page + "</td><td>" + chg + "</td></tr>";
        }).join("");
      }
      showSuccess("Comparison complete.");
    } catch (e) {
      showError(e.message || "Comparison failed.");
      tbody.innerHTML = '<tr><td colspan="2" class="muted center">Error occurred.</td></tr>';
    } finally {
      hideLoading(btn);
    }
  }

  // --- Chat ---
  function bindChat() {
    document.getElementById("btn-build").addEventListener("click", handleBuildIndex);
    document.getElementById("btn-ask").addEventListener("click", handleAsk);
  }

  async function handleBuildIndex() {
    const btn = document.getElementById("btn-build");
    const files = document.getElementById("chat-files").files;
    const meta = document.getElementById("chat-meta");

    if (!files.length) { showError("Please upload at least one file."); return; }

    const config = getChatConfig();
    showLoading(btn);
    try {
      const json = await ApiClient.buildChatIndex(files, config);
      currentSession = json.session_id || config.sessionId || null;
      meta.textContent = "Indexed. session=" + (currentSession || "(none)") + ", k=" + json.k;
      showSuccess("Index built successfully.");
    } catch (e) {
      showError(e.message || "Indexing failed.");
      meta.textContent = "Indexing failed.";
    } finally {
      hideLoading(btn);
    }
  }

  async function handleAsk() {
    const btn = document.getElementById("btn-ask");
    const q = document.getElementById("chat-q").value.trim();
    const ans = document.getElementById("chat-answer");
    const config = getChatConfig();

    if (!q) { showError("Please enter a question."); return; }
    if (config.useSessionDirs && !currentSession) {
      showError("Build the index first (session-based mode is ON).");
      return;
    }

    config.sessionId = currentSession;
    showLoading(btn);
    try {
      const json = await ApiClient.queryChatbot(q, config);
      ans.textContent = json.answer || "No answer.";
      showSuccess("Answer received.");
    } catch (e) {
      showError(e.message || "Query failed.");
      ans.textContent = "Error: " + e.message;
    } finally {
      hideLoading(btn);
    }
  }

  function getChatConfig() {
    return {
      sessionId: document.getElementById("chat-session").value.trim() || null,
      useSessionDirs: document.getElementById("chat-sessionized").checked,
      k: parseInt(document.getElementById("chat-k").value) || 5,
      chunkSize: parseInt(document.getElementById("chat-chunk").value) || 1000,
      chunkOverlap: parseInt(document.getElementById("chat-overlap").value) || 200,
    };
  }

  return { init };
})();

document.addEventListener("DOMContentLoaded", () => UIController.init());
