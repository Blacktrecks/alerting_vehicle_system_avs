"""One SIMULATED input sequence, advanced only by the existing node owner."""
from time import monotonic

from app import demo, node
from app.alr import AlertManager
from app.prx import PRX_THRESHOLDS_CM
from rte.sim_support import (SIM_bInjectVibrationEdges, SIM_bSensorsSimulated, SIM_bSetDistanceCm,
                             SIM_tGetLinks, gpio_disabled)
from sim import network, radio_lab, vehicles

SPEEDS = (.5, 1, 2, 4)
CLOSING_RATES = (25, 50, 100)  # cm per simulated second
HOLD_MS = 2800
CLEAR = demo.CLEAR_CM
GUIDED = "Guided demonstration"
LIMITS = {level: cm for cm, level in PRX_THRESHOLDS_CM}
DISTANCES = {"normal": CLEAR, "approach": (CLEAR + LIMITS[1]) // 2, "caution": 120,
             "warning": 60, "danger": 20, "missing": 0, "clear": CLEAR}
SCENES = {
    GUIDED: ("normal", "approach", "caution", "warning", "danger", "impact", "prepare",
             "submit", "receive", "driver", "clear", "recover"),
    "Normal driving": ("normal",),
    "Approach obstacle": ("normal", "caution", "warning", "danger"),
    "Critical proximity": ("danger",),
    "Collision": ("impact",),
    "Remote hazard": ("remote",),
    "Hazard cleared": ("remote", "cancel"),
    "Radio loss": ("loss",),
    "Radio recovery": ("loss", "restore"),
    "Sensor unavailable": ("missing",),
    "Multiple alerts": ("first", "second"),
}
PEER = {"remote": "danger", "cancel": "clear", "first": "warning", "second": "danger"}
NOTES = {
    "normal": "Normal driving · Check the clear front reading.",
    "approach": "Closing gap · The SIMULATED vehicle approaches the barrier.",
    "impact": "Impact · Inject vibration edges and observe the local warning.",
    "prepare": "Hazard message · Use the recorded impact and its measured gap.",
    "submit": "Transmission · A signs the impact frame for B. Reception is pending.",
    "receive": "Receiver validation · B checks the signed SIMULATED frame.",
    "driver": "Driver warning · Inspect B’s remote alert while A still faces the barrier.",
    "clear": "Clearance · Move the barrier away and send signed CLEAR from A.",
    "recover": "Recovery · Check the local reading and B’s remote warning.",
    "loss": "Radio loss · Virtual peer offline. The Pi keeps its connections.",
    "restore": "Recovery · Virtual peer available again.",
    "missing": "Sensor unavailable · No echo means no usable distance.",
    **{key: f"Front gap · {key.upper()} at or below {LIMITS[i]} cm after confirmation."
       for i, key in enumerate(("caution", "warning", "danger"), 1)},
}


def now_ms():
    return int(monotonic() * 1000)


def routes():
    return [key for key, link in zip(vehicles.RADIOS, SIM_tGetLinks()) if link and link.simulated is True]


class Playback:
    def __init__(self):
        self.clear()

    def clear(self):
        self.scene, self.status = GUIDED, "idle"
        self.index, self.elapsed, self.speed, self.rate = 0, 0, 1, 50
        self.vehicle, self.radio = "V2", "mesh"
        self.stage, self.note = "", "Choose a scenario or adjust the front gap."
        self.pending = self.sample = self.target = None
        self.receiver = AlertManager()
        self.receipt = None
        self.supervise = self.reviewed = False

    def snapshot(self):
        note = self.note
        if self.target is not None:
            note = f"Approaching barrier · SIMULATED target {self.target} cm at {self.rate} cm/s."
        return dict(source="SIMULATED", scene=self.scene, stage=self.stage, note=note,
                    index=self.index, count=len(SCENES[self.scene]), status=self.status,
                    elapsed=round(self.elapsed / 1000, 2), speed=self.speed, rate=self.rate,
                    closing=self.target is not None and self.status == "playing",
                    vehicle=self.vehicle, radio=self.radio, supervise=self.supervise,
                    receipt=self.receipt, remote=self.receiver.remote_level(now_ms()))

    def finish(self, status="stopped", reason="Playback stopped. Inputs retained."):
        if self.pending:
            radio_lab.cancel_simulated(self.pending)
            self.pending = None
        node.NODE_tRuntime().scenario_step = None
        self.target, self.supervise = None, False
        self.status, self.note = status, reason
        node.NODE_tRuntime().log("SIMULATED " + reason)

    def reset(self):
        if self.pending:
            radio_lab.cancel_simulated(self.pending)
        node.NODE_tRuntime().scenario_step = None
        self.clear()
        network.reset_peers()

    def control(self, p):
        action = p.get("action")
        scene = p.get("scene", self.scene)
        rate, speed = p.get("rate", self.rate), p.get("speed", self.speed)
        peer, route = p.get("vehicle", self.vehicle), p.get("radio", self.radio)
        if (type(scene) is not str or scene not in SCENES or type(rate) is not int or rate not in CLOSING_RATES
                or type(speed) not in (int, float) or speed not in SPEEDS
                or type(peer) is not str or peer not in vehicles.VEHICLES or route not in vehicles.RADIOS
                or action not in ("play", "step", "pause", "resume", "stop", "reset", "speed")):
            return 400, {"error": "Invalid SIMULATED playback request"}
        if gpio_disabled() or not SIM_bSensorsSimulated():
            return 409, {"error": "Requires SIMULATED sensors and outputs"}
        runtime = node.NODE_tRuntime()
        active = self.status in ("paused", "playing")
        # A second page can still show Play or a different selection until its next poll.
        if active and (action == "play" or (action == "step" and scene != self.scene)):
            return 409, {"error": "Playback already active. Stop or reset before switching scenarios."}
        if action in ("reset", "play") or (action == "step" and not active):
            available = routes()
            if action != "reset" and PEER.keys() & set(SCENES[scene]) and route not in available:
                return 409, {"error": "Select a SIMULATED transport"}
            if not node.reset_scenario(local_only=len(available) != len(vehicles.RADIOS)):
                return 409, {"error": "Finish the active test before starting playback"}
            self.reset()
            self.scene, self.rate, self.speed = scene, rate, speed
            self.vehicle, self.radio = peer, route
            if action != "reset":
                runtime.scenario_step = self.tick
                self.previous = now_ms()
                self.status = "playing" if action == "play" else "paused"
                self.advance()
        elif action == "speed":
            self.speed, self.rate = speed, rate
        elif action == "pause" and self.status == "playing":
            self.status = "paused"
        elif action == "resume" and self.status == "paused":
            self.status, self.previous = "playing", now_ms()
            if self.supervise:
                self.supervise, self.note = False, NOTES[self.stage]
        elif action == "stop" and active:
            self.finish()
        elif action == "step" and active:
            if self.target is not None:
                # Finish the interrupted ramp before the next stage can replace its input.
                self.status = "paused"
                self.elapsed += (self.gap - self.target) * 1000 / self.rate
                self.move_to(self.target)
                return 200, self.snapshot()
            if self.stage == "impact" and self.scene == GUIDED and self.sample is None:
                return 409, {"error": "Wait for impact confirmation"}
            if self.scene == GUIDED and self.stage == "danger" and runtime.level != 3:
                return 409, {"error": "Wait for confirmed DANGER before impact"}
            self.status, self.supervise = "paused", False
            self.elapsed = self.due
            self.advance()
        else:
            return 409, {"error": "Playback changed. Check the current stage."}
        return 200, self.snapshot()

    def move_to(self, gap):
        self.gap = gap
        if not SIM_bSetDistanceCm(round(gap)):
            self.finish("failed", "Distance input refused")
        elif gap == self.target:
            self.target = None
            self.due = self.elapsed + HOLD_MS

    def tick(self, now):
        r = node.NODE_tRuntime()
        if self.stage == "impact" and r.impact and self.sample is None:
            self.sample = r.distance_cm
        if self.status != "playing":
            return
        delta = max(0, now - self.previous) * self.speed
        self.previous = now
        self.elapsed += delta
        if self.target is not None:
            self.move_to(max(self.target, self.gap - delta * self.rate / 1000))
            return
        if self.elapsed >= self.due:
            if self.scene == GUIDED and self.stage == "warning" and "mesh" not in routes() and not self.reviewed:
                self.reviewed = self.supervise = True
                self.status = "paused"
                self.note = "Optional supervised RF in Radio Lab. Resume continues with SIMULATED packets only."
                return
            self.advance()

    def advance(self):
        try:
            self.apply_stage()
        except Exception:
            self.finish("failed", "Scenario error")
            raise

    def apply_stage(self):
        steps = SCENES[self.scene]
        if self.index == len(steps):
            self.finish("complete", "Scenario complete · " + self.scene)
            return
        key = self.stage = steps[self.index]
        self.index += 1
        self.due = self.elapsed + HOLD_MS
        self.note = NOTES.get(key)
        r = node.NODE_tRuntime()
        if key in DISTANCES:
            gap = DISTANCES[key]
            if self.index > 1 and key in ("approach", "caution", "warning", "danger") and self.status == "playing":
                self.gap, self.target = DISTANCES[steps[self.index - 2]], gap
            elif not SIM_bSetDistanceCm(gap):
                return self.finish("failed", "Distance input refused")
        if key == "impact" and not SIM_bInjectVibrationEdges(r.imp.min_edges):
            return self.finish("failed", "Impact input refused")
        if key in ("loss", "restore"):
            network.configure(dict(vehicle=self.vehicle, available=key == "restore"))
            self.note = self.vehicle + " · " + self.note
        if key in PEER:
            vehicle = self.vehicle if key != "second" else next(k for k in vehicles.VEHICLES if k != self.vehicle)
            result = vehicles.send_scripted_alert(vehicle, PEER[key], self.radio)
            if not result["delivered"]:
                return self.finish("failed", result["message"])
            self.note = f"{vehicle} → Pi · {PEER[key].upper()} queued on SIMULATED {self.radio}."
        if key == "prepare" and self.sample is None:
            return self.finish("failed", "No confirmed impact to share")
        if key in ("submit", "clear"):
            self.pending = radio_lab.submit_simulated("A", "B", "IMPACT" if key == "submit" else "CLEAR",
                                                      distance=self.sample if key == "submit" else CLEAR)
            if "raw" not in self.pending:
                self.pending = None
                return self.finish("failed", "Transmission failed")
        if key in ("receive", "clear"):
            status, row = radio_lab.receive_simulated(self.pending)
            self.pending = None
            if status != 200 or row["signature"] != "VALID":
                return self.finish("failed", "No validated reception")
            self.receipt = row
            self.receiver.on_remote(now_ms(), dict(row["payload"], simulated=True), "mesh")
        r.log("SIMULATED " + self.note)


player = Playback()
node.on_shutdown(player.clear)
