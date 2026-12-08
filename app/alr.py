"""ALR: alert manager. Buzzer and LED patterns (no PWM), radio alerts, remote alert handling.

Patterns: level 1 = 200 ms on / 800 ms off, level 2 = 200 / 300, level 3 = continuous.
Impact = 2 s continuous buzzer + rapid LED flashing. A remote alert = two short beeps and the LED on
for its hold time (2.5 x the sender period of the radio it arrived on: zigbee 2.5 s, mesh/LoRa 12.5 s).
A beep sounds only for a NEW alert or an ESCALATION (higher level, or kind impact), not for every packet.
The same (node, kind, level) seen within 2 s on both radios counts as one alert. The last 5 remote
alerts are kept. Radio alerts are sent while level >= 2 or an impact is active, Zigbee at most once per
1 s and Meshtastic at most once per 5 s (LoRa airtime is scarce).

``AlertManager`` is pure logic (explicit time, returns actions); ``ALR_vStep`` does the RTE I/O.
Buzzer and LED are ALWAYS forced off by ``ALR_vShutdown``.

State machines: three orthogonal machines whose outputs are OR-ed exactly as today:
- Local level machine: OFF, PATTERN_L1, PATTERN_L2, STEADY_L3
- Impact machine: IDLE, ACTIVE (2 s buzzer + rapid LED)
- Remote machine: IDLE, BEEPING (two beeps), LED_HOLD (LED on for hold time)
"""

from enum import IntEnum
from rte import (RTE_KIND_IMPACT, RTE_KIND_PROXIMITY, RTE_tGetMeshAlert, RTE_tGetZigbeeAlert,
                 RTE_u16SendMeshAlert, RTE_u16SendZigbeeAlert, RTE_vSetBuzzer, RTE_vSetLed,
                 RTE_vWriteRemoteAlertLevel)

from .names import APP_node_name

ALR_LEVEL_PATTERNS_MS = {1: (200, 1000), 2: (200, 500)}     # level: (on time, period)
ALR_IMPACT_BUZZER_MS = 2000
ALR_IMPACT_LED_TOGGLE_MS = 100
ALR_REMOTE_BEEP_MS = 150                                    # two beeps: on, off, on, off, each 150 ms
ALR_REMOTE_HOLD_MS = {"zigbee": 2500, "mesh": 12500}        # 2.5 x the sender period of each radio
ALR_DEDUP_WINDOW_MS = 2000                                  # same (node, kind, level) on both radios = one alert
ALR_REMOTE_HISTORY = 5                                      # last remote alerts kept
ALR_TX_PERIOD_MS = {"zigbee": 1000, "mesh": 5000}
ALR_RX_DRAIN_MAX = 8


class ALRLocalState(IntEnum):
    """Local alert level machine (drives buzzer/LED pattern)."""
    OFF = 0
    PATTERN_L1 = 1
    PATTERN_L2 = 2
    STEADY_L3 = 3


class ALRImpactState(IntEnum):
    """Impact alert machine (2 s continuous buzzer + rapid LED)."""
    IDLE = 0
    ACTIVE = 1


class ALRRemoteState(IntEnum):
    """Remote alert machine (beep on new/escalated, LED hold after)."""
    IDLE = 0
    BEEPING = 1
    LED_HOLD = 2


class AlertManager:
    def __init__(self):
        self._level = 0
        self._level_since = 0
        self._impact_prev = 0
        self._impact_start = None
        self._remote_beep_start = None
        self._remote_hold_until = -1
        self._remote_level = 0
        self.remote_alerts = []                            # last ALR_REMOTE_HISTORY alerts, newest first
        self.last_remote = None
        self._last_tx = dict.fromkeys(ALR_TX_PERIOD_MS)
        self._now_ms = 0
        # State machines (orthogonal; outputs OR-ed exactly as before)
        self.local_state = ALRLocalState.OFF
        self.impact_state = ALRImpactState.IDLE
        self.remote_state = ALRRemoteState.IDLE

    def on_remote(self, now_ms, alert, radio):
        """Register a valid alert received from another node over ``radio``.

        The same (node, kind, level) within ALR_DEDUP_WINDOW_MS counts as one alert: no history entry,
        no beep. A beep sounds only for a new alert or an escalation (higher level, or kind impact).
        """
        entry = {"radio": radio, "received_ms": now_ms, "age_s": 0.0,
                "node": alert["node"], "name": APP_node_name(alert["node"]),
                "kind": alert["kind"], "level": alert["level"],
                "distance_cm": alert["distance_cm"], "seq": alert.get("seq")}
        self.last_remote = entry
        if any(a["node"] == entry["node"] and a["kind"] == entry["kind"] and
               a["level"] == entry["level"] and now_ms - a["received_ms"] < ALR_DEDUP_WINDOW_MS
               for a in self.remote_alerts):
            return
        self.remote_alerts.insert(0, entry)
        del self.remote_alerts[ALR_REMOTE_HISTORY:]
        if alert["level"] >= 1 or alert["kind"] == RTE_KIND_IMPACT:
            escalated = (self._remote_level == 0 or alert["level"] > self._remote_level
                         or alert["kind"] == RTE_KIND_IMPACT)
            if escalated:
                self._remote_beep_start = now_ms
            self._remote_level = alert["level"]
            self._remote_hold_until = now_ms + ALR_REMOTE_HOLD_MS[radio]

    def remote_level(self, now_ms):
        return self._remote_level if now_ms < self._remote_hold_until else 0

    def _remote_beep(self, now_ms):
        if self._remote_beep_start is None:
            return 0
        step = (now_ms - self._remote_beep_start) // ALR_REMOTE_BEEP_MS
        return 1 if 0 <= step < 4 and step % 2 == 0 else 0

    def _transition_local(self, level):
        """Local level machine: OFF / PATTERN_L1 / PATTERN_L2 / STEADY_L3."""
        match level:
            case 0:
                self.local_state = ALRLocalState.OFF
            case 1:
                self.local_state = ALRLocalState.PATTERN_L1
            case 2:
                self.local_state = ALRLocalState.PATTERN_L2
            case _ if level >= 3:
                self.local_state = ALRLocalState.STEADY_L3
            case _:
                raise AssertionError(f"unreachable ALR local state for level {level}")

    def _transition_impact(self, now_ms, impact):
        """Impact machine: IDLE -> ACTIVE on rising edge, back to IDLE after 2 s."""
        match self.impact_state:
            case ALRImpactState.IDLE:
                if impact and not self._impact_prev:
                    self._impact_start = now_ms
                    self.impact_state = ALRImpactState.ACTIVE
            case ALRImpactState.ACTIVE:
                if now_ms - self._impact_start >= ALR_IMPACT_BUZZER_MS:
                    self.impact_state = ALRImpactState.IDLE
                    self._impact_start = None
            case _:
                raise AssertionError(f"unreachable ALR impact state {self.impact_state}")
        self._impact_prev = 1 if impact else 0

    def _transition_remote(self, now_ms):
        """Remote machine: IDLE -> BEEPING on new/escalated alert, then LED_HOLD until hold expires."""
        match self.remote_state:
            case ALRRemoteState.IDLE:
                if now_ms < self._remote_hold_until:
                    self.remote_state = ALRRemoteState.LED_HOLD
            case ALRRemoteState.BEEPING:
                step = (now_ms - self._remote_beep_start) // ALR_REMOTE_BEEP_MS
                if step >= 4 or now_ms >= self._remote_hold_until:
                    self.remote_state = ALRRemoteState.LED_HOLD
            case ALRRemoteState.LED_HOLD:
                if now_ms >= self._remote_hold_until:
                    self.remote_state = ALRRemoteState.IDLE
            case _:
                raise AssertionError(f"unreachable ALR remote state {self.remote_state}")
        # Enter BEEPING on escalation (handled in on_remote, but check here for time-based)
        if self._remote_beep_start is not None and now_ms < self._remote_hold_until:
            step = (now_ms - self._remote_beep_start) // ALR_REMOTE_BEEP_MS
            if 0 <= step < 4:
                self.remote_state = ALRRemoteState.BEEPING

    def update(self, now_ms, level, impact, distance_cm):
        """Compute outputs. Returns ``{"buzzer", "led", "send": [(radio, kind, level, distance_cm)]}``.

        The remote alert history is refreshed here so that ``age_s`` follows the node clock.
        """
        self._now_ms = now_ms
        for a in self.remote_alerts:
            a["age_s"] = round((now_ms - a["received_ms"]) / 1000.0, 1)
        if self.last_remote is not None:
            self.last_remote["age_s"] = round((now_ms - self.last_remote["received_ms"]) / 1000.0, 1)
        if level != self._level:
            self._level, self._level_since = level, now_ms

        # State machine transitions (order matters: local, impact, remote)
        self._transition_local(level)
        self._transition_impact(now_ms, impact)
        self._transition_remote(now_ms)

        # Compute outputs from state machines (bit-identical to old logic)
        impact_on = self.impact_state == ALRImpactState.ACTIVE
        impact_led = impact_on and ((now_ms - self._impact_start) // ALR_IMPACT_LED_TOGGLE_MS) % 2 == 0

        match self.local_state:
            case ALRLocalState.STEADY_L3:
                local = 1
            case ALRLocalState.PATTERN_L1 | ALRLocalState.PATTERN_L2:
                on_ms, period = ALR_LEVEL_PATTERNS_MS[self._level]
                local = 1 if (now_ms - self._level_since) % period < on_ms else 0
            case _:
                local = 0

        buzzer = 1 if (impact_on or local or self._remote_beep(now_ms)) else 0
        led = 1 if (impact_led or local or now_ms < self._remote_hold_until) else 0

        send = []
        if level >= 2 or impact_on:
            kind, send_level = (RTE_KIND_IMPACT, 3) if impact_on else (RTE_KIND_PROXIMITY, level)
            for radio, period in ALR_TX_PERIOD_MS.items():
                last = self._last_tx[radio]
                if last is None or now_ms - last >= period:
                    self._last_tx[radio] = now_ms
                    send.append((radio, kind, send_level, distance_cm))
        return {"buzzer": buzzer, "led": led, "send": send}

    @property
    def active(self):
        return bool(self._level >= 1 or self._impact_prev or self._now_ms < self._remote_hold_until)


_SENDERS = {"zigbee": RTE_u16SendZigbeeAlert, "mesh": RTE_u16SendMeshAlert}


def ALR_vShutdown():
    """Force buzzer and LED off. Safe to call at any time."""
    RTE_vSetBuzzer(0)
    RTE_vSetLed(0)


def ALR_vStep(manager, now_ms, level, impact, distance_cm, on_rx=None, on_tx=None, buzzer_min=0, led_min=0):
    """Poll both radios for remote alerts, apply buzzer/LED outputs, send alerts.

    ``on_rx(radio, alert)`` / ``on_tx(radio, kind, level)`` are optional notification hooks.
    ``buzzer_min`` / ``led_min`` (0/1) keep an output on for a manual test pulse; they are OR-ed with the pattern.
    Returns the actions dict from ``AlertManager.update``.
    """
    for radio, getter in (("zigbee", RTE_tGetZigbeeAlert), ("mesh", RTE_tGetMeshAlert)):
        for _ in range(ALR_RX_DRAIN_MAX):
            alert = getter()
            if alert is None:
                break
            manager.on_remote(now_ms, alert, radio)
            if on_rx:
                on_rx(radio, alert)
    RTE_vWriteRemoteAlertLevel(manager.remote_level(now_ms))
    actions = manager.update(now_ms, level, impact, distance_cm)
    actions["buzzer"] |= 1 if buzzer_min else 0
    actions["led"] |= 1 if led_min else 0
    RTE_vSetBuzzer(actions["buzzer"])
    RTE_vSetLed(actions["led"])
    for radio, kind, send_level, distance in actions["send"]:
        sent = _SENDERS[radio](kind, send_level, distance)
        if sent > 0 and on_tx:
            on_tx(radio, kind, send_level)
    return actions
