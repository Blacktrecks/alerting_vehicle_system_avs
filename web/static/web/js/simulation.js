"use strict";
let studioState;
const transport = byId("transport");
function resetBody() {
  return studioState.mesh?.simulated && studioState.zigbee?.simulated ? {} : {scope:"local"};
}
function sceneBlock() {
  return sensorBlock(studioState) || (peerScenarios.includes(byId("scene").value) && transport.disabled ?
    "Virtual alerts require a SIMULATED radio" : "");
}
function radioLabel(link) {
  if (link?.simulated) return "SIMULATED";
  if (link?.simulated !== false) return "unavailable";
  return link.connected ? "REAL · connected" : "REAL · offline";
}
onState(s => {
  studioState = s;
  const blocked = sensorBlock(s);
  byId("scenarios").disabled = !s.running;
  byId("scene").disabled = byId("vehicle").disabled = !!blocked;
  const pair = s.mesh?.expected && s.mesh.simulated === false ?
    "REAL · A " + (s.xiao_connected ? "connected" : "offline") +
    " · B " + (s.mesh.connected ? "connected" : "offline") : radioLabel(s.mesh);
  put("sources", !s.running ? blocked : "Sensors and GPIO · " + s.output_source +
    " | LoRa Meshtastic · " + pair + " | Zigbee · " + radioLabel(s.zigbee));
  for (const id of ["dist-slider","dist-value","dist-set","vib-count","vib-set","scenario-reset"])
    byId(id).disabled = !!blocked;
  document.querySelectorAll("[data-cm]").forEach(b => b.disabled = !!blocked);
  const routes = [...transport.options];
  for (const option of routes) option.disabled = s[option.value]?.simulated !== true;
  const route = routes.find(o => !o.disabled);
  if (route && s[transport.value]?.simulated !== true) transport.value = route.value;
  for (const id of ["transport","alert-level","peer-cm","alert-send"])
    byId(id).disabled = !!blocked || !route;
  put("peer-gate", blocked || (!route ? "Virtual alerts require a SIMULATED radio. Loss and recovery affect virtual vehicles only." :
    "Only SIMULATED transports can receive virtual alerts."));
  for (const option of byId("scene").options)
    option.disabled = !!blocked || (!route && peerScenarios.includes(option.value));
  byId("restart").disabled = !!blocked;
  for (const id of ["play","step","pause"]) byId(id).disabled = !!sceneBlock();
  displayPlayback(s.playback);
  if(s.playback && !blocked && !slider.matches(":active") && document.activeElement!==number &&
     !number.dataset.edit && rangeCm(s)!==null)slider.value=number.value=rangeCm(s);
  if(s.vehicles)byId("road").replaceChildren(...["Pi","V2","V3"].map(k=>{
    const v=s.vehicles[k], b=el("b",undefined,"badge");
    b.append(icon("dashboard")," "+k+" · "+(!v?"Local":!v.available?"Offline":v.last?v.last.kind+" "+v.last.distance_cm+" cm":"Available"));
    return b;
  }));
  put("demo-gate", demoBlock(s));
  byId("demo-start").disabled = !!demoBlock(s) || byId("demo-state").textContent !== "idle";
  put("scenario", blocked || resolveState(s) + " · " + (rangeCm(s) ?? "—") +
    " cm · Impact threshold " + s.impact_min_edges + " edges · Remote L" + s.remote_level);
  put("actual", sceneBlock() || "Actual · "+resolveState(s)+" · "+(rangeCm(s)??"—")+" cm · Remote L"+s.remote_level);
});
async function inject(path, body, message) {
  const r = await api("/api/sim/" + path + "/", "POST", body);
  put("sim-result", r.ok ? message : r.data.error || "Request failed");
}
const slider = byId("dist-slider");
const number = byId("dist-value");
slider.oninput = () => {number.dataset.edit="1";number.value=slider.value;};
number.oninput = () => {number.dataset.edit="1";slider.value=number.value;};
function applyDistance(value) {
  delete number.dataset.edit;
  if (value) number.value = slider.value = value;
  inject("distance", {distance_cm:value}, value ? value + " cm applied" : "No echo applied");
}
byId("dist-set").onclick = () => {
  if (number.value && number.reportValidity()) applyDistance(number.valueAsNumber);
};
document.querySelectorAll("[data-cm]").forEach(b => b.onclick = () => applyDistance(Number(b.dataset.cm)));
byId("vib-set").onclick = () => inject("vibration", {count:byId("vib-count").value}, "Edges injected");
byId("alert-send").onclick = () => inject("remote-alert", {
  vehicle:byId("vehicle").value, script:byId("alert-level").value, radio:byId("transport").value, cm:byId("peer-cm").valueAsNumber
}, "Alert queued locally");

const scenes=["Guided demonstration","Normal driving","Approach obstacle","Critical proximity",
  "Collision","Radio loss","Radio recovery","Sensor unavailable",...peerScenarios];
for(const name of scenes)byId("scene").add(new Option(name,name));
const displayPlayback=playbackControls(()=>({vehicle:byId("vehicle").value,radio:transport.value}));
byId("scenario-reset").onclick=()=>byId("restart").click();
