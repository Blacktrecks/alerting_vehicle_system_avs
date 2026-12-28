"use strict";
onState(s => {
  byId("scenarios").disabled = !fullSimulation(s);
  put("demo-gate", demoBlock(s));
  byId("demo-start").disabled = !!demoBlock(s) || byId("demo-state").textContent !== "idle";
  put("scenario", fullSimulation(s) ? resolveState(s) + " · " + (rangeCm(s) ?? "—") +
    " cm · Impact threshold " + s.impact_min_edges + " edges · Remote L" + s.remote_level :
    "Start the runtime with SIMULATED sensors and both radios in Settings.");
});
async function inject(path, body, message) {
  const r = await api("/api/sim/" + path + "/", "POST", body);
  put("sim-result", r.ok ? message : r.data.error || "Request failed");
}
const slider = byId("dist-slider");
const number = byId("dist-value");
slider.oninput = () => number.value = slider.value;
number.oninput = () => slider.value = number.value;
function applyDistance(value) {
  if (value) number.value = slider.value = value;
  inject("distance", {distance_cm:value}, value ? value + " cm applied" : "No echo applied");
}
byId("dist-set").onclick = () => {
  if (number.value && number.reportValidity()) applyDistance(number.valueAsNumber);
};
document.querySelectorAll("[data-cm]").forEach(b => b.onclick = () => applyDistance(Number(b.dataset.cm)));
byId("vib-set").onclick = () => inject("vibration", {count:byId("vib-count").value}, "Edges injected");
byId("alert-send").onclick = () => inject("remote-alert", {
  vehicle:byId("vehicle").value, script:byId("alert-level").value, radio:byId("transport").value
}, "Alert queued locally");
