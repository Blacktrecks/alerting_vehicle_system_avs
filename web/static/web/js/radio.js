"use strict";
/* Radio tab: live packets table (GET /api/packets/), filters, detail sheet, send test.
   Columns come from the keys the rows really have, so nothing is invented here. */

const REFRESH_MS = 1000;
let paused = false;
let timer = null;

function filterParams() {
  const params = new URLSearchParams({ limit: "200" });
  const pick = function (id, key) {
    const value = document.getElementById(id).value;
    if (value) params.set(key, value);
  };
  pick("filter-radio", "radio");
  pick("filter-direction", "direction");
  pick("filter-result", "result");
  const within = document.getElementById("filter-within").value;
  if (within) params.set("within", within);
  return params;
}

function columns(rows) {
  const keys = ["time", "radio", "direction", "result", "source", "dest", "raw_hex", "provenance"];
  rows.forEach(function (row) {
    Object.keys(row).forEach(function (key) {
      if (keys.indexOf(key) < 0 && keys.length < 9) keys.push(key);
    });
  });
  return keys;
}

async function loadPackets() {
  if (paused) return;
  const result = await api("/api/packets/?" + filterParams().toString());
  if (!result.ok) { toast(result.data.error || "packets query failed", true); return; }
  const rows = result.data.rows || [];
  const text = document.getElementById("filter-text").value.trim().toLowerCase();
  const shown = text ? rows.filter(function (r) {
    return JSON.stringify(r).toLowerCase().indexOf(text) >= 0;
  }) : rows;
  paintTable(shown);
}

function paintTable(rows) {
  const body = document.getElementById("packets");
  const keys = columns(rows);
  const head = document.querySelector("#messages-card thead tr");
  head.innerHTML = "";
  keys.forEach(function (key) { head.appendChild(el("th", key)); });
  body.innerHTML = "";
  rows.slice(0, 200).forEach(function (row) {
    const tr = el("tr", "", "row-click");
    keys.forEach(function (key) {
      const value = row[key];
      tr.appendChild(el("td", value === undefined || value === null ? "" : String(value),
        typeof value === "number" ? "num" : ""));
    });
    tr.addEventListener("click", function () { openDetail(row); });
    body.appendChild(tr);
  });
}

function openDetail(row) {
  const sheet = document.getElementById("packet-detail");
  document.getElementById("packet-detail-body").textContent = JSON.stringify(row, null, 2);
  sheet.hidden = false;
}

document.getElementById("packet-close").addEventListener("click", function () {
  document.getElementById("packet-detail").hidden = true;
});

document.getElementById("pause").addEventListener("click", function () {
  document.getElementById("resume").disabled = false;
  paused = true;
  clearInterval(timer);
  timer = null;
});

document.getElementById("resume").addEventListener("click", function () {
  document.getElementById("resume").disabled = true;
  paused = false;
  loadPackets();
  start();
});

document.getElementById("mesh-test").addEventListener("click", async function () {
  const text = document.getElementById("test-text").value;
  const result = await api("/api/mesh/test/", "POST", { text: text, confirm: true });
  document.getElementById("send-result").textContent = result.ok
    ? "sent: " + JSON.stringify(result.data)
    : "refused: " + (result.data.error || result.status);
  loadPackets();
});

function start() {
  if (timer) clearInterval(timer);
  timer = setInterval(loadPackets, REFRESH_MS);
}

["filter-radio", "filter-direction", "filter-result", "filter-within", "filter-text"].forEach(function (id) {
  document.getElementById(id).addEventListener("change", loadPackets);
});

loadPackets();
start();
