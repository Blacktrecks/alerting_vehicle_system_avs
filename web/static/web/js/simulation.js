"use strict";
const distSlider = document.getElementById("dist-slider");
const vibSlider = document.getElementById("vib-slider");
let sendTimer = null;
let thresholds = null; // Loaded from API: { clear, caution, warning, danger }.

/* Build preset buttons from thresholds_cm API values (one value inside each zone). */
function buildPresets() {
  if (!thresholds) { return; }
  const container = document.getElementById("preset-buttons");
  container.replaceChildren();
  // Clear: a value above the highest threshold (e.g., 300 cm).
  const clearBtn = el("button", "Clear (300)", "btn");
  clearBtn.type = "button";
  clearBtn.dataset.dist = "300";
  clearBtn.addEventListener("click", function () { setPreset(300); });
  container.appendChild(clearBtn);
  // Caution: midpoint between caution and warning thresholds.
  const cautionVal = Math.round((thresholds.caution + thresholds.warning) / 2);
  const cautionBtn = el("button", "Caution (" + cautionVal + ")", "btn");
  cautionBtn.type = "button";
  cautionBtn.dataset.dist = String(cautionVal);
  cautionBtn.addEventListener("click", function () { setPreset(cautionVal); });
  container.appendChild(cautionBtn);
  // Warning: midpoint between warning and danger thresholds.
  const warningVal = Math.round((thresholds.warning + thresholds.danger) / 2);
  const warningBtn = el("button", "Warning (" + warningVal + ")", "btn");
  warningBtn.type = "button";
  warningBtn.dataset.dist = String(warningVal);
  warningBtn.addEventListener("click", function () { setPreset(warningVal); });
  container.appendChild(warningBtn);
  // Danger: midpoint between danger and 0.
  const dangerVal = Math.round(thresholds.danger / 2);
  const dangerBtn = el("button", "Danger (" + dangerVal + ")", "btn");
  dangerBtn.type = "button";
  dangerBtn.dataset.dist = String(dangerVal);
  dangerBtn.addEventListener("click", function () { setPreset(dangerVal); });
  container.appendChild(dangerBtn);
  // No echo: sets slider label to "no echo".
  const noEchoBtn = el("button", "No echo", "btn");
  noEchoBtn.type = "button";
  noEchoBtn.dataset.dist = "0";
  noEchoBtn.addEventListener("click", function () { setPreset(0, true); });
  container.appendChild(noEchoBtn);
}

function setPreset(value, isNoEcho) {
  distSlider.value = Math.min(400, value);
  const out = document.getElementById("dist-out");
  if (isNoEcho) {
    out.textContent = "no echo";
  } else {
    out.textContent = value + " cm";
  }
  setDistance(value);
}

async function setDistance(value) {
  const r = await api("/api/sim/distance/", "POST", { distance_cm: Number(value) });
  if (!r.ok) { toast(r.data.error || "failed", true); }
}

distSlider.addEventListener("input", function () {
  document.getElementById("dist-out").textContent = distSlider.value + " cm";
  clearTimeout(sendTimer);
  sendTimer = setTimeout(function () { setDistance(distSlider.value); }, 120);
});
// Preset buttons are built dynamically from thresholds_cm (see buildPresets).
vibSlider.addEventListener("input", function () {
  document.getElementById("vib-out").textContent = vibSlider.value + " edges";
});
document.getElementById("vib-inject").addEventListener("click", async function () {
  const r = await api("/api/sim/vibration/", "POST", { count: Number(vibSlider.value) });
  toast(r.ok ? "Injected " + vibSlider.value + " edges" : (r.data.error || "failed"), !r.ok);
});
document.querySelectorAll("[data-v]").forEach(function (b) {
  b.addEventListener("click", async function () {
    const radio = document.getElementById("radio").value;
    const r = await api("/api/sim/remote-alert/", "POST", { vehicle: b.dataset.v, script: b.dataset.s, radio: radio });
    toast(r.ok ? r.data.message : (r.data.error || "failed"), !r.ok);
  });
});

onState(function (s) {
  const simulated = s.simulation.sensors;
  document.getElementById("sensor-note").textContent = simulated
    ? "The distance sensor is simulated: the slider drives it."
    : "The distance sensor is real hardware: the simulation controls are disabled.";
  [distSlider, vibSlider, document.getElementById("vib-inject")].forEach(function (c) { c.disabled = !simulated; });
  // Disable preset buttons and show reason inline.
  document.querySelectorAll("#preset-buttons .btn").forEach(function (b) {
    b.disabled = !simulated;
    if (!simulated) {
      b.title = "Sensor is real hardware";
    } else {
      b.title = "";
    }
  });
  document.getElementById("remote-note").textContent = s.mesh.simulated
    ? "The Pi's LoRa modem is simulated: scripted vehicles deliver straight into it."
    : "The Pi's LoRa modem is real: set SIM_V2_PORT / SIM_V3_PORT (or *_HOST) so the extra boards transmit over LoRa.";
  // Load thresholds from API if not already loaded.
  if (!thresholds && s.thresholds_cm) {
    thresholds = s.thresholds_cm;
    buildPresets();
  }
});
