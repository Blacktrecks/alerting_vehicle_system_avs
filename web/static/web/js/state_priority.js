"use strict";
/* State priority (Prompt 3, testable): the highest-priority state wins the banner.
   Pure function, no DOM. Exported for node tests and used by dashboard.js. */

const STATE_PRIORITY = ["CONNECTION LOST", "SENSOR FAULT", "IMPACT", "DANGER", "WARNING", "CAUTION", "NO TARGET", "CLEAR"];

function linkStatus(link, radio) {
  if (!link?.connected) return "OFFLINE";
  if (link.simulated) return "SIMULATED LINK";
  if (radio === "mesh") return "PROTOCOL READY";
  return link.owned && link.usb_present && ["serial","zigbee"].includes(link.transport)
    ? "USB CONNECTED" : "SERIAL OPEN";
}

function rangeCm(s) {
  if (!s?.running || s.output_source === "DISABLED" || s.connection_lost || s.sensor_fault || s.no_target ||
      (s.sensor_status && s.sensor_status !== "VALID") || s.sample_age_ms >= 500) return null;
  return Number.isFinite(s.distance_cm) && s.distance_cm >= 2 && s.distance_cm <= 400 ? s.distance_cm : null;
}

function resolveState(s) {
  if (!s || s.connection_lost) return "CONNECTION LOST";
  if (s.running === false) return "RUNTIME STOPPED";
  if (s.sensor_fault) return "SENSOR FAULT";
  if (s.impact) return "IMPACT";
  const level = Number(s.level || 0);
  if (level >= 3) return "DANGER";
  if (level === 2) return "WARNING";
  if (level === 1) return "CAUTION";
  if (s.no_target) return "NO TARGET";
  if (s.running && rangeCm(s) === null) return "NO DATA";
  if (s.sensor_status && s.sensor_status !== "VALID") return "NO DATA";
  if (s.distance_cm === null || s.distance_cm === 0 || (s.running && s.distance_cm === undefined)) return "NO DATA";
  return "CLEAR";
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { STATE_PRIORITY, resolveState, rangeCm, linkStatus };
}
