"use strict";
/* System tab: mode card, system info from GET /api/system/, export center, token notice, reset. */

async function loadSystem() {
  const result = await api("/api/system/");
  if (!result.ok) { toast(result.data.error || "system snapshot failed", true); return; }
  const data = result.data;
  const body = document.getElementById("system-rows");
  body.innerHTML = "";

  addRow(body, "Versions", JSON.stringify(data.versions));
  const chip = data.gpiochip || {};
  addRow(body, "GPIO chip", (chip.in_use || chip.label || "-") + " · " + ((chip.chips || []).join(", ")));
  const byId = data.serial_by_id || {};
  addRow(body, "Serial by-id", byId.dir + " (" + (byId.exists ? "present" : "missing") + ")");
  Object.keys(byId.devices || {}).forEach(function (key) {
    addRow(body, key, JSON.stringify(byId.devices[key]));
  });
  const step = data.step_time || {};
  addRow(body, "Steps", String(data.steps));
  addRow(body, "Step time", "last " + step.last_ms + " ms · avg " + step.avg_ms + " ms · max " + step.max_ms +
    " ms · slow " + step.slow_steps);
  addRow(body, "Runtime thread", data.runtime_thread_alive ? "alive" : "not running");
  addRow(body, "Mode", (data.mode || {}).mode + " (" + ((data.mode || {}).source || "-") + ")");

  const env = document.getElementById("env-rows");
  if (env) {
    env.innerHTML = "";
    Object.keys(data.env || {}).forEach(function (key) { addRow(env, key, data.env[key]); });
  }

  paintCounters(data);
  paintMode(data);
}

function addRow(body, name, value) {
  const tr = el("tr");
  tr.appendChild(el("td", name));
  tr.appendChild(el("td", String(value), "mono"));
  body.appendChild(tr);
}

async function paintCounters() {
  const result = await api("/api/state/");
  if (!result.ok) return;
  const counters = result.data.counters || {};
  document.getElementById("counters-line").textContent = JSON.stringify(counters);
}

function paintMode(data) {
  const mode = data.mode || {};
  /* Human-readable mode text instead of raw "1 (env)" */
  const modeText = mode.mode === "simulation" ? "Simulation" : mode.mode === "hardware" ? "Hardware" : mode.mode || "Unknown";
  const sourceText = mode.source === "env" ? "from environment" : mode.source === "user" ? "set by user" : mode.source || "";
  document.getElementById("mode-line").textContent = modeText + (sourceText ? " (" + sourceText + ")" : "");
  
  /* Disable HW button with reason if no hardware available */
  const hwBtn = document.getElementById("to-hw");
  const simBtn = document.getElementById("to-sim");
  const subsystems = mode.subsystems || {};
  let hasRealHardware = false;
  Object.keys(subsystems).forEach(function (name) {
    if (subsystems[name].state === "REAL") hasRealHardware = true;
  });
  
  if (!hasRealHardware && mode.mode !== "hardware") {
    hwBtn.disabled = true;
    hwBtn.title = "No hardware detected. Check the Hardware tab for details.";
  } else {
    hwBtn.disabled = false;
    hwBtn.title = "";
  }
  
  if (mode.mode === "hardware") {
    simBtn.disabled = true;
    simBtn.title = "Already in hardware mode";
  } else {
    simBtn.disabled = false;
    simBtn.title = "";
  }
  
  const body = document.getElementById("subsystems");
  body.innerHTML = "";
  Object.keys(subsystems).forEach(function (name) {
    const sub = subsystems[name];
    const tr = el("tr");
    tr.appendChild(el("td", name));
    tr.appendChild(el("td", sub.state, sub.state === "REAL" ? "pass" : (sub.state === "REFUSED" ? "fail" : "")));
    tr.appendChild(el("td", sub.reason || ""));
    body.appendChild(tr);
  });
}

document.getElementById("to-sim").addEventListener("click", function () { switchMode("simulation"); });
document.getElementById("to-hw").addEventListener("click", function () { switchMode("hardware"); });

document.getElementById("reset-counters").addEventListener("click", async function () {
  confirmDialog("Reset counters", "Level counts, vibration edges and impacts go back to zero.", async function () {
    const result = await api("/api/counters/reset/", "POST", {});
    toast(result.ok ? "Counters reset" : (result.data.error || "refused"), !result.ok);
    paintCounters();
  });
});

document.getElementById("token-save").addEventListener("click", async function () {
  const token = document.getElementById("token").value;
  const result = await api("/api/access/token/", "POST", { token: token });
  document.getElementById("token-notice").textContent = result.ok
    ? "Token accepted for this session." : (result.data.error || "refused");
});

/* Threshold editor: load current values, edit, apply. */
const DEFAULT_THRESHOLDS = [[30, 3], [80, 2], [150, 1]];
const LEVEL_NAMES = { 3: "DANGER", 2: "WARNING", 1: "CAUTION" };

async function loadThresholds() {
  const result = await api("/api/thresholds/");
  if (!result.ok) return;
  const data = result.data;
  const body = document.getElementById("threshold-rows");
  body.innerHTML = "";
  (data.thresholds_cm || DEFAULT_THRESHOLDS).forEach(function (pair) {
    const tr = el("tr");
    tr.appendChild(el("td", LEVEL_NAMES[pair[1]] || "level " + pair[1]));
    const td = el("td");
    const input = el("input");
    input.type = "number";
    input.min = "2";
    input.max = "400";
    input.step = "1";
    input.value = String(pair[0]);
    input.dataset.level = String(pair[1]);
    input.className = "threshold-input";
    td.appendChild(input);
    tr.appendChild(td);
    body.appendChild(tr);
  });
  document.getElementById("hysteresis-input").value = String(data.hysteresis_cm);
}

document.getElementById("thresholds-save").addEventListener("click", async function () {
  const inputs = document.querySelectorAll(".threshold-input");
  const thresholds = [];
  inputs.forEach(function (input) {
    thresholds.push([parseInt(input.value, 10), parseInt(input.dataset.level, 10)]);
  });
  const hysteresis = parseInt(document.getElementById("hysteresis-input").value, 10);
  const result = await api("/api/thresholds/set/", "POST", { thresholds: thresholds, hysteresis: hysteresis });
  const msg = document.getElementById("thresholds-msg");
  if (result.ok) {
    msg.textContent = "Applied.";
    toast("Thresholds updated");
  } else {
    msg.textContent = result.data.error || "refused";
    toast(msg.textContent, true);
  }
});

document.getElementById("thresholds-default").addEventListener("click", async function () {
  const result = await api("/api/thresholds/set/", "POST", { thresholds: DEFAULT_THRESHOLDS, hysteresis: 5 });
  const msg = document.getElementById("thresholds-msg");
  msg.textContent = result.ok ? "Defaults restored." : (result.data.error || "refused");
  loadThresholds();
});

loadSystem();
setInterval(loadSystem, 5000);
loadThresholds();
