"use strict";
/* Hardware tab: pins from /api/system/, pulses, burst and watch jobs, sim inputs, test report.
   A job that is queued answers 202; its result appears later in the report, not in the click. */

const MAX_MS = 2000;

function showSub(sub) {
  document.querySelectorAll(".subtabs button").forEach(function (b) {
    b.classList.toggle("active", b.dataset.sub === sub);
  });
  ["bench", "sim-inputs", "test-report"].forEach(function (name) {
    document.getElementById("sub-" + name).hidden = name !== sub;
  });
}

document.querySelectorAll(".subtabs button").forEach(function (b) {
  b.addEventListener("click", function () { showSub(b.dataset.sub); });
});

/* Show the sub-tab from the URL query parameter (?sub=...) or from the page context.
   This makes /hardware/?sub=sim-inputs and /simulation/ (which renders hardware.html with subtab=sim-inputs) work. */
const urlParams = new URLSearchParams(window.location.search);
const subFromUrl = urlParams.get("sub");
if (subFromUrl && ["bench", "sim-inputs", "test-report"].includes(subFromUrl)) {
  showSub(subFromUrl);
} else if (window.PAGE_CONTEXT && window.PAGE_CONTEXT.subtab) {
  showSub(window.PAGE_CONTEXT.subtab);
} else {
  // Check the current path: /simulation/ and /tests/ render hardware.html with a subtab context.
  const path = window.location.pathname;
  if (path === "/simulation/") {
    showSub("sim-inputs");
  } else if (path === "/tests/") {
    showSub("test-report");
  }
}

async function loadPins() {
  const result = await api("/api/system/");
  if (!result.ok) return;
  const body = document.getElementById("pins");
  body.innerHTML = "";
  const rows = (result.data.pins || {}).rows || [];
  const levels = (result.data.pins || {}).levels || {};
  rows.forEach(function (row) {
    const tr = el("tr");
    const pin = row.pin || row.name || row.gpio || "";
    tr.appendChild(el("td", String(pin), "mono"));
    tr.appendChild(el("td", row.label || row.net || ""));
    tr.appendChild(el("td", row.function || row.role || ""));
    const level = levels[pin];
    tr.appendChild(el("td", level === undefined ? "-" : String(level), "num"));
    body.appendChild(tr);
  });
}

async function runJob(name) {
  const out = document.getElementById(name.replace(/_/g, "-") + "-result");
  const result = await api("/api/tests/run/", "POST", { name: name, confirm: true });
  const row = result.data.results && result.data.results[0];
  if (out) out.textContent = row ? row.status + ": " + row.detail : (result.data.error || "refused");
  loadReport();
}

document.querySelectorAll("[id^='run-']").forEach(function (button) {
  button.addEventListener("click", function () { runJob(button.id.slice(4)); });
});

async function pulse(output) {
  const duration = Number(document.getElementById("pulse-ms").value);
  if (duration > MAX_MS) { toast("Pulse refused: over " + MAX_MS + " ms", true); return; }
  const result = await api("/api/pulse/" + output + "/", "POST", { duration_ms: duration, confirm: true });
  document.getElementById("bench-result").textContent = result.ok
    ? output + ": " + JSON.stringify(result.data)
    : output + " refused: " + (result.data.error || result.status);
}

document.getElementById("pulse-buzzer").addEventListener("click", function () { pulse("buzzer"); });
document.getElementById("pulse-led").addEventListener("click", function () { pulse("led"); });

async function loadReport() {
  const result = await api("/api/tests/");
  if (!result.ok) return;
  const body = document.getElementById("test-rows");
  body.innerHTML = "";
  (result.data.results || []).forEach(function (row) {
    const tr = el("tr");
    tr.appendChild(el("td", row.name));
    tr.appendChild(el("td", row.status, row.status === "PASS" ? "pass" : (row.status === "FAIL" ? "fail" : "skip")));
    tr.appendChild(el("td", row.detail || ""));
    body.appendChild(tr);
  });
}

document.getElementById("run-all").addEventListener("click", function () {
  runJob("all");
});

async function loadHistory() {
  const history = await api("/api/sensors/history/?seconds=30&limit=60");
  if (!history.ok) return;
  drawChart("distance-chart", history.data.rows || [], "distance_cm", 1000, "var(--purple)");
  const vibration = await api("/api/sensors/history/?seconds=30&limit=60");
  drawChart("vibration-chart", vibration.data.rows || [], "edges", 20, "var(--green)");
}

function drawChart(id, rows, key, max, colour) {
  const svg = document.getElementById(id);
  const polyline = svg.querySelector("polyline");
  const points = rows.slice().reverse().map(function (row, i) {
    const value = Number(row[key] || 0);
    const x = (i / Math.max(rows.length - 1, 1)) * 300;
    const y = 60 - (Math.min(value, max) / max) * 56;
    return x.toFixed(1) + "," + y.toFixed(1);
  }).join(" ");
  polyline.setAttribute("points", points);
  polyline.setAttribute("stroke", colour);
}

document.getElementById("dist-set").addEventListener("click", async function () {
  const value = Number(document.getElementById("dist-slider").value);
  const result = await api("/api/sim/distance/", "POST", { distance_cm: value, confirm: true });
  document.getElementById("sim-result").textContent = result.ok ? "distance " + value : (result.data.error || "refused");
});

document.getElementById("dist-slider").addEventListener("input", function (e) {
  document.getElementById("dist-value").textContent = e.target.value;
});

document.getElementById("vib-set").addEventListener("click", async function () {
  const count = Number(document.getElementById("vib-count").value);
  const result = await api("/api/sim/vibration/", "POST", { edges: count, confirm: true });
  document.getElementById("sim-result").textContent = result.ok ? "edges " + count : (result.data.error || "refused");
});

document.getElementById("alert-send").addEventListener("click", async function () {
  const level = Number(document.getElementById("alert-level").value);
  const result = await api("/api/sim/remote_alert/", "POST", { level: level, confirm: true });
  document.getElementById("sim-result").textContent = result.ok ? "alert " + level : (result.data.error || "refused");
});

loadPins();
loadHistory();
loadReport();
setInterval(loadHistory, 2000);
