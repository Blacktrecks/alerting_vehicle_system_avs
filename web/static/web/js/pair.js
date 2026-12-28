"use strict";
(() => {
  const field = name => document.getElementById("pair-" + name);
  const latest = field("latest");
  const source = field("source"), dest = field("dest"), kind = field("kind"), text = field("text");
  const columns = {timestamp:"UTC", direction:"Flow", route:"Route", kind:"Type",
    provenance:"Transport", outcome:"Result", signature:"HMAC", latency_ms:"ms", details:"Message & metrics"};
  let rendered;
  const show = v => v == null ? "—" : typeof v === "object" ? JSON.stringify(v) : String(v);
  const summary = r => [r.timestamp, r.provenance, r.source + " → " + r.dest, r.kind,
    show(r.payload), r.signature && "HMAC " + r.signature, r.outcome].filter(Boolean).join(" · ");

  function render(data) {
    if (latest) {
      const row = data.history.find(r => r.direction === "RX");
      latest.textContent = row ? summary(row) : "No pair reception recorded";
      return;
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
      const values = {...row, timestamp:row.timestamp.slice(11, 23), route:row.source + " → " + row.dest};
      const more = el("details");
      more.append(el("summary", typeof row.payload === "string" ? row.payload : "Inspect"),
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
    else (latest || field("nodes")).textContent = "Pair monitor offline · status unavailable";
  }

  if (!latest) {
    Object.values(columns).forEach(title => field("head").append(el("th", title)));
    function preview() {
      text.hidden = kind.value !== "TEXT";
      field("preview").textContent = "SIMULATED · " + source.value + " → " + dest.value + " · " +
        (text.hidden ? "Signed " + kind.value + " test · isolated from road alerts" : "Text · software only");
    }
    const other = v => v === "A" ? "B" : "A";
    source.onchange = () => { dest.value = other(source.value); preview(); };
    dest.onchange = () => { source.value = other(dest.value); preview(); };
    field("swap").onclick = () => { source.value = dest.value; source.onchange(); };
    kind.onchange = preview;
    preview();
    field("send").onclick = async () => {
      field("send").disabled = true;
      field("result").textContent = "SIMULATED · Sending…";
      const r = await api("/api/radio-lab/", "POST", {source:source.value, dest:dest.value,
        mode:"SIMULATED", kind:kind.value, text:text.value});
      field("result").textContent = r.ok ? summary(r.data) : r.data.error || r.data.outcome || "Request failed";
      field("send").disabled = false;
      refresh();
    };
  }
  refresh();
  setInterval(refresh, 2000);
})();
