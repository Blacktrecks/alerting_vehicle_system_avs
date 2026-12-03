"use strict";
/* Shared shell: API calls with CSRF, 500 ms poll with a 2 s timeout, heartbeat, mode pill, toast. */

const CSRF = document.querySelector('meta[name="csrf-token"]').content;
const POLL_MS = 500;
const FETCH_TIMEOUT_MS = 2000;
const stateListeners = [];

let lastGood = null;          // last good state payload
let connectionLost = false;

async function api(path, method, body) {
  const controller = new AbortController();
  const timer = setTimeout(function () { controller.abort(); }, FETCH_TIMEOUT_MS);
  const options = { method: method || "GET", headers: { "X-CSRFToken": CSRF }, signal: controller.signal };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  try {
    const response = await fetch(path, options);
    let data = {};
    try { data = await response.json(); } catch (e) { /* empty body */ }
    return { ok: response.ok, status: response.status, data: data };
  } catch (e) {
    return { ok: false, status: 0, data: {}, error: e.name === "AbortError" ? "timeout" : String(e) };
  } finally {
    clearTimeout(timer);
  }
}

function toast(message, bad) {
  const box = document.getElementById("toast");
  box.textContent = message;
  box.className = "toast" + (bad ? " bad" : "");
  box.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(function () { box.hidden = true; }, 3500);
}

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) { node.textContent = text; }
  if (className) { node.className = className; }
  return node;
}

function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", "#i-" + name);
  svg.appendChild(use);
  return svg;
}

function onState(fn) { stateListeners.push(fn); }

function setChip(id, label, connected, simulated, ageS) {
  const chip = document.getElementById(id);
  const parts = [label + ": " + (connected ? "connected" : "offline")];
  if (simulated) parts.push("(SIMULATED)");
  if (ageS !== undefined && ageS !== null) parts.push("last RX " + ageS + " s ago");
  chip.textContent = parts.join(" ");
  chip.className = "chip " + (connected ? (simulated ? "chip-sim" : "chip-ok") : "chip-bad");
}

function beat() {
  const dot = document.getElementById("heartbeat");
  dot.classList.remove("beat");
  void dot.offsetWidth;                    // restart the animation on every successful poll
  dot.classList.add("beat");
}

function showLost(ageS) {
  const s = { connection_lost: true, lost_age_s: ageS };
  stateListeners.forEach(function (fn) { fn(s); });
}

async function poll() {
  const result = await api("/api/state/");
  if (result.ok) {
    const s = result.data;
    lastGood = s;
    connectionLost = false;
    document.getElementById("badge-sim").hidden = !s.simulation.any;
    setChip("chip-mesh", "LoRa Meshtastic", s.mesh.connected, s.mesh.simulated, s.mesh.last_rx_age_s);
    setChip("chip-zigbee", "Zigbee", s.zigbee.connected, s.zigbee.simulated, s.zigbee.last_rx_age_s);
    setModePill(s.mode || null);
    beat();
    stateListeners.forEach(function (fn) { fn(s); });
  } else {
    connectionLost = true;
    const age = lastGood ? Math.round((Date.now() / 1000) - lastGood.server_time) : null;
    setChip("chip-mesh", "LoRa Meshtastic", false, false);
    setChip("chip-zigbee", "Zigbee", false, false);
    toast("Connection lost" + (age !== null ? " (" + age + " s)" : ""), true);
    showLost(age);
  }
  setTimeout(poll, POLL_MS);
}

function setModePill(mode) {
  if (!mode) return;
  document.querySelectorAll(".mode-pill button").forEach(function (b) {
    b.classList.toggle("active", b.dataset.mode === mode);
  });
}

/* Mode switch: confirm first, then POST /api/mode/ and show the per-subsystem result. */
function confirmDialog(title, text, onYes) {
  const dialog = document.getElementById("confirm-dialog");
  document.getElementById("confirm-title").textContent = title;
  document.getElementById("confirm-text").textContent = text;
  document.getElementById("confirm-progress").textContent = "";
  dialog.hidden = false;
  document.getElementById("confirm-yes").onclick = async function () {
    dialog.hidden = true;
    await onYes();
  };
  document.getElementById("confirm-no").onclick = function () { dialog.hidden = true; };
}

async function switchMode(mode) {
  confirmDialog("Switch mode", "Outputs will be switched off, the runtime restarts and takes a few seconds. " +
    "Confirm to switch to " + mode + ".", async function () {
    const result = await api("/api/mode/", "POST", { mode: mode, confirm: true });
    if (!result.ok) { toast("Mode stays as it was: " + (result.data.error || "refused"), true); return; }
    const subs = result.data.subsystems || {};
    const lines = Object.keys(subs).map(function (k) {
      return k + ": " + subs[k].state + (subs[k].reason ? " (" + subs[k].reason + ")" : "");
    });
    toast("Mode " + result.data.mode + " — " + lines.join("; "));
    document.getElementById("confirm-progress").textContent = lines.join("; ");
  });
}

document.querySelectorAll(".mode-pill button").forEach(function (b) {
  b.addEventListener("click", function () { switchMode(b.dataset.mode); });
});

document.querySelectorAll("[data-nav]").forEach(function (a) {
  if (a.dataset.nav === document.body.dataset.page) { a.classList.add("active"); }
});

document.getElementById("stop-all").addEventListener("click", function () {
  confirmDialog("Stop all", "Switches the buzzer and the LED off now.", async function () {
    const result = await api("/api/outputs/off/", "POST", {});
    toast(result.ok ? "Buzzer and LED switched off" : (result.data.error || "refused"), !result.ok);
  });
});

poll();
