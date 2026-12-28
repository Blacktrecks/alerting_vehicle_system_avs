"use strict";
/* Dashboard tab: banner, big distance, proximity bar, 30 s sparkline, outputs, remote alerts,
   last log lines, demo drawer. Frontend stays under 120 KB: no chart library, plain SVG. */

const HISTORY_POINTS = 60;                 // 30 s at 2 Hz
const history = [];
const MAX_CM = 400;                        // mcd/ultrasonic.py US_MAX_CM

function paint(s) {
  const word = resolveState(s);
  const banner = document.getElementById("banner");
  banner.dataset.state = word;
  document.getElementById("banner-word").textContent = word;
  const distance = s.connection_lost || s.running === false || word === "NO DATA" ? "--" :
      (s.distance_cm === null || s.distance_cm === undefined ? "--" : s.distance_cm);
  document.body.classList.toggle("lost", !!s.connection_lost);
  document.getElementById("banner-distance").textContent = distance + " cm";
  const trend = typeof s.trend === "string" ? s.trend
      : (s.trend && s.trend.state !== undefined ? s.trend.state + " " + s.trend.cm_per_s + " cm/s" : "");
  document.getElementById("banner-trend").textContent = distance === "--" ? "" : trend;
  document.getElementById("distance").innerHTML = distance + '<small> cm</small>';

  const marker = document.getElementById("proximity-marker");
  const cm = typeof distance === "number" ? distance : null;
  marker.hidden = cm === null;
  if (cm !== null) marker.style.left = Math.min(100, (cm / MAX_CM) * 100) + "%";

  if (cm === null) history.length = 0;
  else history.push(cm);
  if (history.length > HISTORY_POINTS) history.shift();
  drawSparkline();

  document.querySelectorAll("#levels span").forEach(function (node) {
    node.classList.toggle("active", (cm !== null || s.level > 0) && Number(node.dataset.level) === Number(s.level));
  });

  setInd("ind-buzzer", s.buzzer);
  setInd("ind-led", s.led);
  setInd("ind-impact", s.impact);
  document.getElementById("counters").textContent =
    "max level " + ((s.counters && s.counters.max_level !== undefined) ? s.counters.max_level : (s.level || 0)) +
    " · vibration edges " + (s.vibration_edges_total || 0) +
    " · impacts " + (s.impacts_total || 0);

  paintRemote(s);
  paintLog(s);
  if (word === "CONNECTION LOST") {
    document.getElementById("banner-trend").textContent =
      s.lost_age_s !== null && s.lost_age_s !== undefined ? "last good update " + s.lost_age_s + " s ago" : "";
  }
}

function setInd(id, on) {
  const node = document.getElementById(id);
  node.classList.toggle("on", Boolean(on));
}

function drawSparkline() {
  // x spans the box by the points actually held, so a short history is not a stub.
  const n = Math.max(history.length, 2);
  const points = history.map(function (cm, i) {
    const x = (i / (n - 1)) * 300;
    const y = 60 - (Math.min(cm, MAX_CM) / MAX_CM) * 56;
    return x.toFixed(1) + "," + y.toFixed(1);
  }).join(" ");
  document.getElementById("spark").setAttribute("points", points);
}

function paintRemote(s) {
  const box = document.getElementById("remote-alerts");
  box.innerHTML = "";
  const alerts = s.remote_alerts || [];
  if (!alerts.length) { box.appendChild(el("p", "None received.", "small")); return; }
  alerts.slice(0, 3).forEach(function (a) {
    const row = el("div", "", "remote-row" + (a.age_s !== undefined && a.age_s < 30 ? " fresh" : " expired"));
    row.appendChild(el("span", a.radio));
    row.appendChild(el("span", "level " + a.level, "num"));
    row.appendChild(el("span", (a.name || "remote") + " " + (s[a.radio].simulated ? "SIMULATED" : ""), "small"));
    row.appendChild(el("span", a.age_s === undefined ? "" : a.age_s + " s", "small mono"));
    box.appendChild(row);
  });
}

function paintLog(s) {
  const list = document.getElementById("last-log");
  list.innerHTML = "";
  (s.events || []).slice(-3).forEach(function (e) {
    const li = el("li", new Date(e.time * 1000).toLocaleTimeString() + "  " + e.text);
    list.appendChild(li);
  });
}

onState(paint);

/* Demo drawer: five scripted steps, run/stop, last run summary. */
async function demoStatus() {
  const result = await api("/api/sim/demo/status/");
  if (!result.ok) return;
  const box = document.getElementById("demo-steps");
  box.innerHTML = "";
  document.getElementById("demo-state").textContent = result.data.running ? "running" : "idle";
  (result.data.steps || []).forEach(function (step) {
    box.appendChild(el("li", step.step + "  " + step.time + "  " + step.result, "mono"));
  });
  document.getElementById("demo-summary").textContent = result.data.summary || "";
}

document.getElementById("demo-start").addEventListener("click", async function () {
  const result = await api("/api/sim/demo/start/", "POST", {});
  toast(result.status === 202 ? "SIMULATED demo started" : (result.data.error || result.data.result?.detail || "refused"), !result.ok);
  demoStatus();
});

document.getElementById("demo-stop").addEventListener("click", async function () {
  const result = await api("/api/sim/demo/stop/", "POST", {});
  toast(result.ok ? "Demo stopped" : (result.data.error || "refused"), !result.ok);
  demoStatus();
});

demoStatus();
setInterval(demoStatus, 2000);
