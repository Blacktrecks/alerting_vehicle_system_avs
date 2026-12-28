"use strict";
onState(s => {
  const enabled = s.running && s.output_source !== "DISABLED";
  put("source", s.running ? s.output_source : null);
  put("reading", (rangeCm(s) ?? "—") + " cm");
  put("age", s.running ? s.sensor_status + " · Sample age " + (s.sample_age_ms ?? "—") + " ms" : "Unavailable");
  put("edges", enabled ? s.vibration_edges_total + " edges" : null);
  put("threshold", enabled ? "Impact " + (s.impact ? "active" : "idle") + " · " +
      s.impact_min_edges + " edges in 300 ms" : "Input unavailable");
  put("pattern", enabled ? s.alert_pattern + " · LED " + (s.led ? "on" : "off") +
    " · Buzzer " + (s.buzzer ? "on" : "off") : null);
  byId("read").disabled = !enabled;
});
byId("read").onclick = async () => {
  const r = await api("/api/distance/read/", "POST", {});
  put("read-result", r.ok ? "Last request · " + (r.data.valid ? r.data.distance_cm + " cm" : "No data") :
      r.data.error || "Read failed");
};
document.querySelectorAll("[data-output]").forEach(b => b.onclick = async () => {
  if (!byId("pulse-ms").reportValidity()) return;
  const ms = byId("pulse-ms").valueAsNumber;
  const r = await api("/api/pulse/" + b.dataset.output + "/", "POST", {duration_ms:ms});
  put("bench-result", r.ok ? b.textContent + " requested · " + ms + " ms" : r.data.error || "Pulse refused");
});

repeat(async () => {
  const result = await api("/api/system/");
  if (result.ok) renderPins(result.data.pins);
}, 5000);
repeat(async () => {
  const r = await api("/api/sensors/history/?seconds=30&limit=100");
  const rows = r.ok ? r.data.rows.reverse() : [];
  const svg = byId("distance-chart");
  svg.replaceChildren();
  let pen = "M", path = "", count = 0;
  for (const [i,row] of rows.entries()) {
    if (!row.valid || row.source !== lastGood?.output_source) { pen = "M"; continue; }
    count++;
    path += pen + (300*i/Math.max(1,rows.length-1)) + " " + (58-row.distance_cm*56/400);
    pen = "L";
  }
  const line = document.createElementNS(svg.namespaceURI,"path");
  line.setAttribute("d",path);
  line.setAttribute("fill","none");
  line.setAttribute("stroke","var(--accent)");
  line.setAttribute("stroke-width","2");
  svg.append(line);
  put("history", count ? lastGood.output_source + " · " + count + " valid samples · 0–400 cm" : "No matching samples");
}, 2000);
