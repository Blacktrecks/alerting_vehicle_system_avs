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
  addRow(body, "GPIO chip", (chip.in_use || chip.label || "-") + " · " + ((chip.found || []).join(", ")));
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
  document.getElementById("mode-line").textContent = (mode.mode || "-") + " (" + (mode.source || "-") + ")";
  const body = document.getElementById("subsystems");
  body.innerHTML = "";
  Object.keys(mode.subsystems || {}).forEach(function (name) {
    const sub = mode.subsystems[name];
    const tr = el("tr");
    tr.appendChild(el("td", name));
    tr.appendChild(el("td", sub.status, sub.status === "READY" ? "pass" : (sub.status === "ERROR" ? "fail" : "")));
    tr.appendChild(el("td", sub.reason || ""));
    body.appendChild(tr);
  });
}

document.getElementById("to-sim").addEventListener("click", function () { switchMode("sim"); });
document.getElementById("to-hw").addEventListener("click", function () { switchMode("hw"); });

document.getElementById("token-save").addEventListener("click", async function () {
  const field = document.getElementById("token");
  const options = { method: "POST", headers: { "X-CSRFToken": CSRF, "X-Dashboard-Token": field.value } };
  field.value = "";
  const notice = document.getElementById("token-notice");
  try {
    const response = await fetch("/api/access/token/", options);
    const data = await response.json();
    notice.textContent = response.ok ? (data.protected ? "Session authorized." : "Protection is off.") : "Token refused.";
  } catch (e) { notice.textContent = "Cannot reach the Pi."; }
});

loadSystem();
setInterval(loadSystem, 5000);
