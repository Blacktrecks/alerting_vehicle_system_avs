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

  /* Plain-language status line for accessibility and quick understanding */
  const statusLine = document.getElementById("status-line");
  if (statusLine) {
    const distance = s.distance_cm !== undefined ? Math.round(s.distance_cm) : null;
    let statusText = "";
    if (word === "IMPACT") {
      statusText = "Impact detected! System locked out.";
    } else if (word === "DANGER") {
      statusText = distance !== null ? "Danger: obstacle at " + distance + " cm. Stop immediately." : "Danger: obstacle very close.";
    } else if (word === "WARNING") {
      statusText = distance !== null ? "Warning: obstacle at " + distance + " cm. Slow down." : "Warning: obstacle approaching.";
    } else if (word === "CAUTION") {
      statusText = distance !== null ? "Caution: obstacle at " + distance + " cm. Stay alert." : "Caution: obstacle in range.";
    } else if (word === "CONNECTION LOST") {
      statusText = "NO DATA: cannot reach the system. Last good update " +
        (s.lost_age_s !== undefined && s.lost_age_s !== null ? s.lost_age_s + " s ago." : "unknown.");
    } else {
      statusText = distance !== null ? "Clear. Nearest obstacle at " + distance + " cm." : "System ready. No obstacles detected.";
    }
    statusLine.textContent = statusText;
  }

  /* Level language: icon + word + shape, never colour alone. */
  const info = levelInfo(Number(s.level || 0));
  const iconUse = document.querySelector("#banner-icon use");
  if (iconUse) iconUse.setAttribute("href", "#i-" + info.icon);
  banner.classList.remove("lvl0", "lvl1", "lvl2", "lvl3");
  banner.classList.add(info.cls);

  /* Impact is a separate, higher-priority banner state. */
  if (s.impact) {
    banner.dataset.state = "IMPACT";
    document.getElementById("banner-word").textContent = "IMPACT";
    const impactIcon = document.querySelector("#banner-icon use");
    if (impactIcon) impactIcon.setAttribute("href", "#i-alert");
  }

  /* Remote alert adds a second line while remote_level > 0. */
  const remoteLine = document.getElementById("banner-remote");
  if (s.remote_level > 0 && s.last_remote_alert) {
    const a = s.last_remote_alert;
    remoteLine.textContent = (a.name || "V" + (a.node || "?")) + " via " + (a.radio || "remote") + ": " +
      levelInfo(a.level).word.toLowerCase() + " at " + (a.distance_cm !== undefined ? a.distance_cm : "?") +
      " cm, " + formatAge(a.age_s || 0) + " ago";
    remoteLine.hidden = false;
  } else {
    remoteLine.hidden = true;
  }

  const distance = s.connection_lost ? "--" :
      (s.distance_cm === null || s.distance_cm === undefined ? "--" : s.distance_cm);
  document.body.classList.toggle("lost", !!s.connection_lost);
  document.getElementById("banner-distance").textContent = distance + " cm";
  const trend = typeof s.trend === "string" ? s.trend
      : (s.trend && s.trend.state !== undefined ? s.trend.state + " " + s.trend.cm_per_s + " cm/s" : "");
  document.getElementById("banner-trend").textContent = trend;
  document.getElementById("distance").innerHTML = distance + '<small> cm</small>';

  /* Sensor fault: hero shows --, banner shows SENSOR FAULT in warning style. */
  if (s.sensor_fault) {
    document.getElementById("distance").innerHTML = '--<small> cm</small>';
    banner.dataset.state = "SENSOR FAULT";
    document.getElementById("banner-word").textContent = "SENSOR FAULT: no valid echo";
    const faultIcon = document.querySelector("#banner-icon use");
    if (faultIcon) faultIcon.setAttribute("href", "#i-alert");
  }

  const marker = document.getElementById("proximity-marker");
  const proximity = document.getElementById("proximity");
  const cm = typeof distance === "number" ? distance : null;
  if (marker && cm !== null) {
    /* Log scale: 2 cm at left, 400 cm at right. Zones from thresholds_cm. */
    const minLog = Math.log(2), maxLog = Math.log(400);
    const clamped = Math.max(2, Math.min(400, cm));
    const pct = ((Math.log(clamped) - minLog) / (maxLog - minLog)) * 100;
    marker.style.left = pct + "%";
    /* Accessible text: "20 centimetres, level 3" */
    if (proximity) {
      proximity.setAttribute("aria-valuenow", String(clamped));
      proximity.setAttribute("aria-valuetext", clamped + " centimetres, level " + s.level);
    }
  }

  history.push(cm);
  if (history.length > HISTORY_POINTS) history.shift();
  drawSparkline();

  document.querySelectorAll("#levels span").forEach(function (node) {
    node.classList.toggle("active", Number(node.dataset.level) === Number(s.level));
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
  paintCards(s);
  if (word === "CONNECTION LOST") {
    document.getElementById("banner-trend").textContent =
      s.lost_age_s !== null && s.lost_age_s !== undefined ? "last good update " + s.lost_age_s + " s ago" : "";
  }
}

function setInd(id, on) {
  const node = document.getElementById(id);
  node.classList.toggle("on", Boolean(on));
}

/* Impact, Last-minute and last-3-events cards from real API data. */
function paintCards(s) {
  const impactCard = document.getElementById("impact-card");
  if (impactCard) {
    const impactsTotal = s.impacts_total || 0;
    const lastImpact = (s.events || []).filter(function (e) { return e.kind === "impact"; }).pop();
    impactCard.innerHTML = '<h2>Impact</h2><p class="num">' + impactsTotal + '</p>' +
      (lastImpact ? '<p class="small">Last: ' + new Date(lastImpact.time * 1000).toLocaleTimeString() + '</p>' : '');
  }
  const lastMinuteCard = document.getElementById("last-minute-card");
  if (lastMinuteCard && s.report) {
    const r = s.report;
    lastMinuteCard.innerHTML = '<h2>Last minute</h2>' +
      '<p class="small">Samples: ' + r.samples + '</p>' +
      '<p class="small">Max level: ' + r.max_level + '</p>' +
      '<p class="small">Min distance: ' + (r.min_distance_cm !== undefined ? r.min_distance_cm : "--") + ' cm</p>' +
      '<p class="small">Impacts: ' + r.impacts + '</p>';
  }
  const eventsBox = document.getElementById("events");
  if (eventsBox) {
    eventsBox.innerHTML = "";
    (s.events || []).slice(-3).forEach(function (e) {
      const row = el("div", "", "event-row");
      row.appendChild(el("span", new Date(e.time * 1000).toLocaleTimeString()));
      row.appendChild(el("span", e.kind || "?"));
      eventsBox.appendChild(row);
    });
  }
}

function drawSparkline() {
  // No target reads as null: plot them at the baseline so a flat "nothing detected"
  // line is still visible inside the box instead of hugging the top edge.
  // x spans the box by the points actually held, so a short history is not a stub.
  const n = Math.max(history.length, 1);
  const points = history.map(function (cm, i) {
    const x = (i / (n - 1)) * 300;
    const y = cm === null ? 56 : 60 - (Math.min(cm, MAX_CM) / MAX_CM) * 56;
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
    row.appendChild(el("span", new Date(a.time * 1000).toLocaleTimeString()));
    row.appendChild(el("span", "level " + a.level, "num"));
    row.appendChild(el("span", a.source || "remote", "small"));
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
  toast(result.ok ? "Demo started" : (result.data.error || "refused"), !result.ok);
  demoStatus();
});

document.getElementById("demo-stop").addEventListener("click", async function () {
  const result = await api("/api/sim/demo/stop/", "POST", {});
  toast(result.ok ? "Demo stopped" : (result.data.error || "refused"), !result.ok);
  demoStatus();
});


