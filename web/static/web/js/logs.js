"use strict";
/* Logs tab: live viewer over GET /api/logs/, filters, DEBUG toggle, copy and downloads. */

const REFRESH_MS = 1000;
let paused = false;
let timer = null;
let seenIds = {};

function logParams() {
  const params = new URLSearchParams({ limit: "200" });
  const level = document.getElementById("filter-level").value;
  const logger = document.getElementById("filter-logger").value.trim();
  const text = document.getElementById("filter-text").value.trim();
  if (level) params.set("level", level);
  if (logger) params.set("logger", logger);
  if (text) params.set("q", text);
  return params;
}

async function loadLog() {
  if (paused) return;
  const result = await api("/api/logs/?" + logParams().toString());
  if (!result.ok) { toast(result.data.error || "log query failed", true); return; }
  const rows = result.data.rows || [];
  const list = document.getElementById("log-lines");
  
  /* Show empty state message if no rows */
  if (rows.length === 0) {
    list.innerHTML = '<li class="empty">No log entries match the current filters.</li>';
    return;
  }
  
  rows.forEach(function (row) {
    if (seenIds[row.id]) return;
    seenIds[row.id] = true;
    /* Add level colour class */
    const levelClass = row.level === "WARNING" ? "log-warning" : row.level === "ERROR" ? "log-error" : "";
    const li = el("li", row.time + "  " + row.level + "  " + row.logger + "  " + row.message, "new " + levelClass);
    list.appendChild(li);
  });
  if (document.getElementById("autoscroll").checked) { list.scrollTop = list.scrollHeight; }
}

document.getElementById("pause").addEventListener("click", function () {
  paused = true;
  clearInterval(timer);
  timer = null;
});

document.getElementById("resume").addEventListener("click", function () {
  paused = false;
  loadLog();
  start();
});

document.getElementById("debug-toggle").addEventListener("click", async function () {
  const result = await api("/api/logs/debug/", "POST", {});
  toast(result.ok ? "DEBUG " + (result.data.debug ? "on" : "off") : (result.data.error || "refused"), !result.ok);
});

document.getElementById("copy-visible").addEventListener("click", function () {
  const text = Array.from(document.querySelectorAll("#log-lines li")).map(function (li) { return li.textContent; }).join("\n");
  if (navigator.clipboard) { navigator.clipboard.writeText(text).then(function () { toast("Copied " + text.split("\n").length + " lines"); }); }
  else { toast("Clipboard not available in this browser", true); }
});

["filter-level", "filter-logger", "filter-text"].forEach(function (id) {
  document.getElementById(id).addEventListener("change", function () {
    seenIds = {};
    document.getElementById("log-lines").innerHTML = "";
    loadLog();
  });
});

loadLog();
start();

function start() {
  if (timer) clearInterval(timer);
  timer = setInterval(loadLog, REFRESH_MS);
}
