"use strict";
/* Shared shell: API calls with CSRF, poll with back-off, stale/offline banner, heartbeat, mode pill, toast. */

const CSRF = document.querySelector('meta[name="csrf-token"]').content;
const POLL_MS = 500;
const FETCH_TIMEOUT_MS = 2000;
const STALE_AFTER_MS = 2000;
const BACKOFF_MAX_MS = 4000;
const stateListeners = [];

let lastGood = null;          // last good state payload
let lastOkMs = null;          // timestamp of last successful poll
let connectionLost = false;
let pollTimer = null;
let pollInFlight = false;
let consecutiveFailures = 0;
let bannerEl = null;
let reconnectedTimer = null;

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

function ensureBanner() {
  if (!bannerEl) {
    bannerEl = document.getElementById("state-banner");
    if (!bannerEl) {
      bannerEl = el("div", "", "state-banner");
      bannerEl.id = "state-banner";
      bannerEl.setAttribute("role", "status");
      bannerEl.setAttribute("aria-live", "polite");
      document.querySelector(".topbar").after(bannerEl);
    }
  }
  return bannerEl;
}

function setBanner(state, message) {
  const banner = ensureBanner();
  banner.textContent = message || state;
  banner.className = "state-banner state-" + state;
  banner.hidden = false;
}

function hideBanner() {
  if (bannerEl) bannerEl.hidden = true;
}

function setStaleClass(stale) {
  document.body.classList.toggle("stale", stale);
}

function schedulePoll(delayMs) {
  clearTimeout(pollTimer);
  pollTimer = setTimeout(poll, delayMs);
}

async function poll() {
  if (pollInFlight) { schedulePoll(POLL_MS); return; }
  if (document.hidden) { schedulePoll(POLL_MS); return; }

  pollInFlight = true;
  const result = await api("/api/state/");
  pollInFlight = false;

  if (result.ok) {
    const s = result.data;
    const wasDisconnected = connectionLost;
    lastGood = s;
    lastOkMs = Date.now();
    connectionLost = false;
    consecutiveFailures = 0;

    document.getElementById("badge-sim").hidden = !s.simulation.any;
    setChip("chip-mesh", "LoRa", s.mesh.connected, s.mesh.simulated, s.mesh.last_rx_age_s);
    setChip("chip-zigbee", "Zigbee", s.zigbee.connected, s.zigbee.simulated, s.zigbee.last_rx_age_s);
    setModePill(s.mode || null);
    beat();
    setStaleClass(false);

    if (!s.running) {
      setBanner("stopped", "RUNTIME STOPPED");
    } else if (wasDisconnected) {
      onReconnected();
    } else {
      hideBanner();
    }

    /* Component states: loading, live, stale, error, empty, simulated, disabled. */
    document.body.classList.toggle("state-loading", lastOkMs === null);
    document.body.classList.toggle("state-live", s.running && !connectionLost);
    document.body.classList.toggle("state-stale", connectionLost);
    document.body.classList.toggle("state-error", consecutiveFailures > 0);
    document.body.classList.toggle("state-empty", s.distance_cm === null || s.distance_cm === undefined);
    document.body.classList.toggle("state-simulated", s.simulation.any);
    document.body.classList.toggle("state-disabled", !s.running);

    stateListeners.forEach(function (fn) { fn(s); });
    schedulePoll(POLL_MS);
  } else {
    consecutiveFailures++;
    connectionLost = true;
    setChip("chip-mesh", "LoRa", false, false);
    setChip("chip-zigbee", "Zigbee", false, false);

    const age = lastOkMs ? Math.round((Date.now() - lastOkMs) / 1000) : null;
    if (age !== null && age >= 2) {
      setStaleClass(true);
      setBanner("offline", "NO DATA: cannot reach the Pi");
      showLost(age);
    } else if (lastOkMs === null) {
      setBanner("loading", "Connecting\u2026");
    }

    /* Keep polling even when hidden so recovery is detected quickly. */
    const backoff = Math.min(POLL_MS * Math.pow(2, consecutiveFailures), BACKOFF_MAX_MS);
    schedulePoll(backoff);
  }
}

function onReconnected() {
  if (reconnectedTimer) clearTimeout(reconnectedTimer);
  setBanner("live", "Reconnected");
  reconnectedTimer = setTimeout(function () {
    hideBanner();
    reconnectedTimer = null;
  }, 3000);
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
  confirmDialog("Outputs off", "Switches the buzzer and the LED off now. A real alert will switch them on again.", async function () {
    const result = await api("/api/outputs/off/", "POST", {});
    toast(result.ok ? "Test outputs off. A real alert will switch them on again." : (result.data.error || "refused"), !result.ok);
  });
});

/* Keyboard shortcuts: 1..5 jump to tabs, ? toggles the shortcut help. */
const SHORTCUT_PAGES = ["/", "/radio/", "/hardware/", "/logs/", "/system/"];

document.addEventListener("keydown", function (event) {
  if (event.target.tagName === "INPUT" || event.target.tagName === "TEXTAREA" || event.target.isContentEditable) return;
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  const index = "12345".indexOf(event.key);
  if (index >= 0 && index < SHORTCUT_PAGES.length) {
    window.location.href = SHORTCUT_PAGES[index];
    return;
  }
  if (event.key === "?") {
    const help = document.getElementById("shortcut-help");
    if (help) help.hidden = !help.hidden;
  }
  if (event.key === "Escape") {
    const help = document.getElementById("shortcut-help");
    if (help) help.hidden = true;
  }
});

const helpClose = document.getElementById("shortcut-help-close");
if (helpClose) helpClose.addEventListener("click", function () {
  document.getElementById("shortcut-help").hidden = true;
});

poll();
