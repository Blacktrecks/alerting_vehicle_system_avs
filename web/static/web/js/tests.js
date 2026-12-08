"use strict";
const TEST_NAMES = { buzzer_led: "Buzzer + LED pulse", ultrasonic: "Ultrasonic single read",
  vibration: "Vibration count", meshtastic: "LoRa Meshtastic send", zigbee: "Zigbee send", rte: "RTE self-test" };
const rows = {};
let running = false; // True while any test is running.

function showResult(res) {
  const row = rows[res.name];
  if (!row) { return; }
  row.badge.textContent = res.status;
  row.badge.className = "badge badge-" + (res.status === "PASS" ? "ok" : res.status === "FAIL" ? "bad" : "warn");
  row.detail.textContent = res.detail;
}

function showSummary(results) {
  const pass = results.filter(function (r) { return r.status === "PASS"; }).length;
  const skip = results.filter(function (r) { return r.status === "SKIP"; }).length;
  const fail = results.filter(function (r) { return r.status === "FAIL"; }).length;
  const summary = document.getElementById("summary");
  summary.textContent = pass + " PASS, " + skip + " SKIP, " + fail + " FAIL";
  summary.hidden = false;
}

function setRunning(state) {
  running = state;
  // Disable all buttons while any test runs.
  document.querySelectorAll("#tests .btn, #run-all").forEach(function (b) { b.disabled = state; });
  // Show/hide spinners.
  Object.keys(rows).forEach(function (name) {
    if (rows[name].spinner) { rows[name].spinner.hidden = !state || name !== currentTest; }
  });
}

let currentTest = null;

async function run(name, button) {
  if (running) { return; } // Prevent multiple runs.
  currentTest = name;
  setRunning(true);
  // Show buzzer warning when running buzzer test.
  const warning = document.getElementById("buzzer-warning");
  if (name === "buzzer_led" || name === "all") { warning.hidden = false; }
  const r = await api("/api/tests/run/", "POST", { name: name });
  if (r.ok) {
    r.data.results.forEach(showResult);
    showSummary(r.data.results);
  } else {
    toast(r.data.error || "failed", true);
  }
  setRunning(false);
  currentTest = null;
  // Hide buzzer warning after test completes.
  warning.hidden = true;
}

const container = document.getElementById("tests");
Object.keys(TEST_NAMES).forEach(function (name) {
  const row = el("div", undefined, "row");
  const badge = el("span", "--", "badge");
  const detail = el("span", "", "small");
  const spinner = el("span", "…", "spinner"); // Per-row spinner.
  spinner.hidden = true;
  const button = el("button", "Run", "btn");
  button.type = "button";
  button.addEventListener("click", function () { run(name, button); });
  row.append(el("b", TEST_NAMES[name]), badge, detail, spinner, button);
  container.appendChild(row);
  rows[name] = { badge: badge, detail: detail, spinner: spinner };
});
document.getElementById("run-all").addEventListener("click", function (e) { run("all", e.target); });
