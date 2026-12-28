"use strict";
(() => {
  const field = name => document.getElementById("pair-" + name);
  const latest = field("latest");
  const source = field("source"), dest = field("dest"), kind = field("kind"), text = field("text");
  const columns = {timestamp:"UTC", direction:"Flow", route:"Route", kind:"Type",
    provenance:"Transport", ack:"Routing ACK", outcome:"Result", signature:"HMAC", latency_ms:"ms", details:"Message & metrics"};
  let rendered, approval, awaiting, sending = false;
  function guard() {
    const ready = !sending && approval?.source === source.value && approval.kind === kind.value;
    field("rf-text").disabled = !ready || kind.value !== "TEXT";
    field("rf-clear").disabled = !ready || kind.value === "TEXT";
  }
  const show = v => v == null ? "—" : typeof v === "object" ? JSON.stringify(v) : String(v);
  const summary = r => [r.timestamp, r.provenance, r.source + " → " + r.dest, r.kind,
    show(r.payload), r.signature && "HMAC " + r.signature, r.outcome].filter(Boolean).join(" · ");

  function render(data) {
    if (latest) {
      const row = data.history.find(r => r.direction === "RX");
      latest.textContent = row ? summary(row) : "No pair reception recorded";
      return;
    }
    approval = data.approval;
    guard();
    field("status").textContent = approval ? "APPROVED · " + approval.source + " · " + approval.kind + (approval.broadcast ? " · CHANNEL BROADCAST" : " · DIRECT") : "RF BLOCKED";
    const result = awaiting && data.history.find(r => r.test_id === awaiting && ["RX","RESULT"].includes(r.direction));
    if (result) {
      field("result").textContent = summary(result);
      awaiting = null;
    }
    field("block").textContent = data.block + " Reported configuration: " + data.compatibility;
    field("nodes").replaceChildren(...Object.entries(data.ids).map(([label, id]) => {
      const n = data.nodes[label];
      const status = n ? ["USB CONNECTED", "PROTOCOL READY", n.region, n.preset,
        "slot " + (n.slot === 0 ? "auto" : show(n.slot)), n.channels.map(c => c.role + " " + (c.name || "(default)")).join(", ")].join(" · ")
        : "No verified USB session";
      return el("p", label + " " + id + " · " + status);
    }));
    const fingerprint = JSON.stringify(data.history);
    if (rendered === fingerprint) return;
    rendered = fingerprint;
    field("rows").replaceChildren(...data.history.map(row => {
      const tr = el("tr");
      const values = {...row, timestamp:row.timestamp.slice(11, 23), route:row.source + (row.broadcast ? " ⇢ Channel ⇢ " : " → ") + row.dest};
      const more = el("details");
      const level = row.payload?.level;
      const title = level == null ? "Inspect" : (level === 0 ? "CLEAR" : "Level " + level);
      more.append(el("summary", typeof row.payload === "string" ? row.payload : title),
        el("p", row.wrapped ? "AVS1 · Signed frame over text" : row.kind),
        el("p", show(row.payload)), el("p", row.timestamp),
        el("p", "Packet ID " + show(row.packet_id) + " · Test ID " + show(row.test_id)),
        el("p", "RSSI " + show(row.rssi) + " dBm · SNR " + show(row.snr) + " dB"));
      for (const key of Object.keys(columns)) {
        const cell = el("td");
        cell.append(key === "details" ? more : show(values[key]));
        tr.append(cell);
      }
      return tr;
    }));
    if (!data.history.length) {
      const cell = el("td","No pair traffic recorded");
      cell.colSpan = Object.keys(columns).length;
      field("rows").insertRow().append(cell);
    }
  }

  let pending = false;
  async function refresh() {
    if (pending || document.hidden) return;
    pending = true;
    const r = await api("/api/radio-lab/");
    pending = false;
    if (r.ok) render(r.data);
    else {
      approval = null;
      if (!latest) guard();
      (latest || field("nodes")).textContent = "Pair monitor offline · status unavailable";
    }
  }

  if (!latest) {
    Object.values(columns).forEach(title => field("head").append(el("th", title)));
    function preview() {
      guard();
      text.hidden = kind.value !== "TEXT";
      field("preview").textContent = "Route · " + source.value + " → " + dest.value + " · " +
        (text.hidden ? "Signed " + kind.value + " · Physical alerts reach Driver Mode after verified reception" : "Text");
    }
    const other = v => v === "A" ? "B" : "A";
    source.onchange = () => { dest.value = other(source.value); preview(); };
    dest.onchange = () => { source.value = other(dest.value); preview(); };
    field("swap").onclick = () => { source.value = dest.value; source.onchange(); };
    kind.onchange = preview;
    preview();
    async function send(mode) {
      if (mode === "RF" && !confirm("Submit one physical " + kind.value + " from " + source.value + (approval.broadcast ? " on AVS_TEST broadcast, observing " : " to ") + dest.value + "?")) return;
      sending = true;
      guard();
      field("send").disabled = true;
      field("result").textContent = mode + " · Pending…";
      const r = await api("/api/radio-lab/", "POST", {source:source.value, dest:dest.value,
        mode, kind:kind.value, text:text.value, broadcast:approval?.broadcast === true});
      field("result").textContent = r.ok ? summary(r.data) : r.data.error || r.data.outcome || "Request failed";
      if (mode === "RF") {
        approval = null;
        awaiting = r.data.test_id;
        if (!r.status) field("result").textContent = "Outcome unknown · Check history before any further action";
      }
      sending = false;
      field("send").disabled = false;
      refresh();
    }
    field("send").onclick = () => send("SIMULATED");
    field("rf-text").onclick = field("rf-clear").onclick = () => send("RF");
  }
  refresh();
  setInterval(refresh, 2000);
})();
