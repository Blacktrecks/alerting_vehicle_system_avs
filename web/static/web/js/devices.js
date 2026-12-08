"use strict";
function linkRow(title, info, extra) {
  const row = el("div", undefined, "row");
  row.append(el("b", title), el("span", info.connected ? "connected" : "offline",
    "badge " + (info.connected ? "badge-ok" : "badge-bad")));
  if (info.simulated) { row.append(el("span", "SIMULATED", "badge badge-sim")); }
  row.append(el("span", extra || "", "small"));
  return row;
}

async function action(id, name) {
  const body = {};
  const r = await api("/api/devices/" + encodeURIComponent(id) + "/" + name + "/", "POST", body);
  toast(r.ok ? (r.data.message || "done") : (r.data.error || "failed"), !r.ok);
  load();
}

/* Two-step confirm: first click arms, second click within 4 s confirms.
   No window.confirm. Uses twoStepConfirm from ui-state.js. */
function twoStepAction(id, name, button) {
  const now = Date.now();
  const result = twoStepConfirm(id + ":" + name, now);
  if (result.confirmed) {
    action(id, name);
  } else {
    /* Armed: change label to "Confirm remove?" and set a timer to reset after 4 s. */
    button.textContent = "Confirm remove?";
    setTimeout(function () { button.textContent = "Remove"; }, 4000);
  }
}

function deviceRow(d) {
  const row = el("div", undefined, "row");
  row.dataset.key = d.id; // For refresh by key.
  row.append(el("b", d.label || d.id));
  // Text badges: state, role, address (not colour only).
  row.append(el("span", d.state || "unknown", "badge" + (d.connected ? " badge-ok" : "")));
  if (d.role) { row.append(el("span", d.role, "badge")); }
  if (d.address || d.port) { row.append(el("span", d.address || d.port, "badge")); }
  if (d.in_use_by_pi) {
    row.append(el("span", "used by the Pi's own radio", "badge badge-warn"));
    return row;
  }
  [["Connect", "connect", false], ["Test message", "test", false],
   ["Disconnect", "disconnect", true], ["Remove", "remove", true]]
    .forEach(function (a) {
      const b = el("button", a[0], "btn");
      b.type = "button";
      if (a[2]) {
        /* Two-step confirm for destructive actions. */
        b.addEventListener("click", function () { twoStepAction(d.id, a[1], b); });
      } else {
        b.addEventListener("click", function () { action(d.id, a[1]); });
      }
      row.append(b);
    });
  return row;
}

/* Pause refresh while a row button has focus or was pressed in the last 2 s.
   This prevents the list from refreshing while the user is interacting with it. */
let lastInteraction = 0;
document.addEventListener("focusin", function (e) {
  if (e.target.closest && e.target.closest("#devices .btn")) { lastInteraction = Date.now(); }
});
document.addEventListener("click", function (e) {
  if (e.target.closest && e.target.closest("#devices .btn")) { lastInteraction = Date.now(); }
}, true);

async function load() {
  // Pause refresh if user interacted with a device button in the last 2 s.
  if (Date.now() - lastInteraction < 2000) { return; }
  const r = await api("/api/devices/");
  if (!r.ok) { return; }
  const radios = document.getElementById("radios");
  radios.replaceChildren(
    linkRow("LoRa Meshtastic modem (Heltec V3)", r.data.radios.meshtastic, r.data.radios.meshtastic.error || ""),
    linkRow("Zigbee (XBee3)", r.data.radios.zigbee, r.data.radios.zigbee.error || ""));
  const vehicles = document.getElementById("vehicles");
  vehicles.replaceChildren();
  r.data.vehicles.forEach(function (v) {
    vehicles.appendChild(linkRow(v.name + " " + v.board, v, (v.node_name || ("node " + v.node_id))));
  });
  // Refresh devices list by key: update changed rows in place, not replaceChildren.
  const list = document.getElementById("devices");
  const existing = new Map();
  Array.from(list.children).forEach(function (row) {
    if (row.dataset.key) { existing.set(row.dataset.key, row); }
  });
  const seen = new Set();
  r.data.devices.forEach(function (d) {
    seen.add(d.id);
    let row = existing.get(d.id);
    if (!row) {
      row = deviceRow(d);
      list.appendChild(row);
    } else {
      // Update in place: replace children but keep the row element.
      const newRow = deviceRow(d);
      row.replaceWith(newRow);
    }
  });
  // Remove rows that no longer exist.
  existing.forEach(function (row, key) {
    if (!seen.has(key)) { row.remove(); }
  });
  if (!r.data.devices.length) {
    list.replaceChildren(el("div", "No saved devices. Plug a board in and press Scan USB.", "small"));
  }
  const log = document.getElementById("device-log");
  log.replaceChildren();
  r.data.log.slice().reverse().forEach(function (e) {
    log.appendChild(el("li", new Date(e.time * 1000).toLocaleTimeString() + "  " + e.action + " " + e.device +
      ": " + e.message + (e.ok ? "" : "  [failed]")));
  });
}

document.getElementById("scan").addEventListener("click", async function () {
  const r = await api("/api/devices/scan/", "POST", {});
  toast(r.ok ? r.data.count + " device(s) found" : "scan failed", !r.ok);
  load();
});
document.getElementById("tcp-add").addEventListener("click", async function () {
  const r = await api("/api/devices/add/", "POST", {
    host: document.getElementById("tcp-host").value, port: document.getElementById("tcp-port").value });
  toast(r.ok ? "Device saved" : (r.data.message || "failed"), !r.ok);
  load();
});
document.getElementById("mesh-test").addEventListener("click", async function () {
  const r = await api("/api/mesh/test/", "POST", {});
  toast(r.ok ? "Test message sent (" + r.data.sent_bytes + " bytes)" : (r.data.error || "failed"), !r.ok);
  load();
});
load();
setInterval(load, 3000);
