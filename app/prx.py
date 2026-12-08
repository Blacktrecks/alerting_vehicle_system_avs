"""PRX: distance -> alert level (pure logic + the thin RTE wrapper).

Levels come from PRX_THRESHOLDS_CM and are confirmed only after PRX_CONFIRM_SAMPLES
consecutive samples agree. Going to a lower (less severe) level additionally needs
PRX_HYSTERESIS_CM of margin above the threshold.

A "no target" reading (no echo, or a distance out of range) is not a fault: it debounces to
level 0 like any other distance. A sensor fault is an echo that cannot be real (already high
before the trigger, stuck high until the timeout) or a driver error; fault readings hold the
previous level, and the fault flag is raised only after PRX_FAULT_CONFIRM_MS of fault
readings. A fault never looks like "Clear".

``PRX`` is pure logic (explicit time argument, no I/O); ``PRX_vStep`` is the thin RTE wrapper.

State machine: CLEAR, CAUTION, WARNING, DANGER, SENSOR_FAULT. Transitions use debounce and hysteresis.
"""

from collections import deque
from enum import IntEnum
from rte import (RTE_DISTANCE_INVALID, RTE_READ_FAULT, RTE_READ_NO_TARGET, RTE_READ_VALID,
                 RTE_u16GetDistanceCm, RTE_u8GetDistanceReadStatus, RTE_vWriteAlertLevel,
                 RTE_vWriteDistanceCm)

PRX_THRESHOLDS_CM = ((30, 3), (80, 2), (150, 1))   # (max distance, level), most severe first
PRX_CONFIRM_SAMPLES = 3
PRX_HYSTERESIS_CM = 5

# Runtime overrides (web threshold editor). None = use the compile-time defaults above.
_PRX_THRESHOLDS_OVERRIDE = None
_PRX_HYSTERESIS_OVERRIDE = None


def PRX_setThresholds(thresholds_cm, hysteresis_cm):
    """Install runtime thresholds; returns the accepted values or raises ValueError.

    ``thresholds_cm`` is a sequence of (max_distance, level) pairs, most severe first:
    distances strictly increasing, levels 1..3 strictly decreasing, max distance <= 400.
    Pass None for either argument to restore the compile-time default.
    """
    global _PRX_THRESHOLDS_OVERRIDE, _PRX_HYSTERESIS_OVERRIDE
    if thresholds_cm is not None:
        pairs = []
        for pair in thresholds_cm:
            limit, level = pair
            limit = int(limit)
            level = int(level)
            if not (2 <= limit <= 400):
                raise ValueError("threshold distance %d cm out of range 2..400" % limit)
            if not (1 <= level <= 3):
                raise ValueError("threshold level %d out of range 1..3" % level)
            if pairs and limit <= pairs[-1][0]:
                raise ValueError("threshold distances must increase")
            if pairs and level >= pairs[-1][1]:
                raise ValueError("threshold levels must decrease with distance")
            pairs.append((limit, level))
        _PRX_THRESHOLDS_OVERRIDE = tuple(pairs)
    else:
        _PRX_THRESHOLDS_OVERRIDE = None
    if hysteresis_cm is not None:
        hyst = int(hysteresis_cm)
        if not (0 <= hyst <= 50):
            raise ValueError("hysteresis %d cm out of range 0..50" % hyst)
        _PRX_HYSTERESIS_OVERRIDE = hyst
    else:
        _PRX_HYSTERESIS_OVERRIDE = None
    return PRX_getThresholds()


def PRX_getThresholds():
    """Current thresholds: overrides when set, otherwise the compile-time defaults."""
    thresholds = _PRX_THRESHOLDS_OVERRIDE if _PRX_THRESHOLDS_OVERRIDE is not None else PRX_THRESHOLDS_CM
    hysteresis = _PRX_HYSTERESIS_OVERRIDE if _PRX_HYSTERESIS_OVERRIDE is not None else PRX_HYSTERESIS_CM
    return [list(t) for t in thresholds], hysteresis
PRX_FAULT_CONFIRM_MS = 3000
PRX_TREND_WINDOW_MS = 1000                                  # display only: last 1 s of valid samples
PRX_TREND_STEADY_CM_PER_S = 2.0
PRX_TREND_MAX_SAMPLES = 20                                  # 100 ms steps over the window


class PRXState(IntEnum):
    """Explicit state machine for the proximity module."""
    CLEAR = 0
    CAUTION = 1
    WARNING = 2
    DANGER = 3
    SENSOR_FAULT = 4


def PRX_u8LevelForDistance(distance_cm):
    """Raw level for a distance, without hysteresis or debounce (boundaries are inclusive)."""
    for limit, level in (PRX_getThresholds()[0]):
        if distance_cm <= limit:
            return level
    return 0


def PRX_trend(samples, now_ms):
    """Approach trend of the last 1 s of valid, median-filtered distances.

    ``samples`` is a list of ``(time_ms, distance_cm)``. Returns
    ``{"state": "closing" | "steady" | "receding", "cm_per_s": slope}``. Display only: it never
    changes the level, the buzzer or the LED.
    """
    window = [(t, d) for t, d in samples if now_ms - t <= PRX_TREND_WINDOW_MS]
    if len(window) < 2:
        return {"state": "steady", "cm_per_s": 0.0}
    n = len(window)
    mean_t = sum(t for t, _ in window) / n
    mean_d = sum(d for _, d in window) / n
    den = sum((t - mean_t) ** 2 for t, _ in window)
    if not den:
        return {"state": "steady", "cm_per_s": 0.0}
    cm_per_s = round((sum((t - mean_t) * (d - mean_d) for t, d in window) / den) * 1000.0, 1)
    if abs(cm_per_s) < PRX_TREND_STEADY_CM_PER_S:
        state = "steady"
    else:
        state = "closing" if cm_per_s < 0 else "receding"
    return {"state": state, "cm_per_s": cm_per_s}


class PRX:
    def __init__(self):
        self.level = 0
        self.state = PRXState.CLEAR
        self.fault = False
        self.no_target = False
        self._pending = 0
        self._count = 0
        self._fault_since = None
        self.samples = deque(maxlen=PRX_TREND_MAX_SAMPLES)   # valid samples, for the display trend
        self.trend = {"state": "steady", "cm_per_s": 0.0}

    def _candidate(self, distance_cm):
        raw = PRX_u8LevelForDistance(distance_cm)
        if raw >= self.level:
            return raw
        # Leaving the current level needs the distance to clear the threshold by the hysteresis.
        return min(self.level, PRX_u8LevelForDistance(distance_cm - PRX_getThresholds()[1]))

    def _transition(self, distance_cm, now_ms, read_status):
        """Switch-case state machine: one branch per state, explicit time argument."""
        match self.state:
            case PRXState.SENSOR_FAULT:
                # Entry action: level held, fault flag raised. Stays until a valid reading
                # debounces back to a level state (a fault never looks like Clear alone).
                if read_status == RTE_READ_FAULT:
                    self.no_target = False
                    return self.level
                self.fault = False
                self._fault_since = None
                self.state = PRXState(self.level)
                return self._debounce(distance_cm, now_ms)

            case PRXState.CLEAR | PRXState.CAUTION | PRXState.WARNING | PRXState.DANGER:
                if read_status == RTE_READ_FAULT:
                    # Fault timer starts on the first fault reading; level is held meanwhile.
                    if self._fault_since is None:
                        self._fault_since = now_ms
                    if now_ms - self._fault_since >= PRX_FAULT_CONFIRM_MS:
                        self.fault = True
                        self.state = PRXState.SENSOR_FAULT
                    self.no_target = False
                    return self.level
                self._fault_since = None
                self.fault = False
                return self._debounce(distance_cm, now_ms)

            case _:
                raise AssertionError("unreachable PRX state: %r" % self.state)

    def _debounce(self, distance_cm, now_ms):
        """Debounce + hysteresis inside a level state; may move to another level state."""
        if distance_cm == RTE_DISTANCE_INVALID:
            self.no_target = True
            candidate = 0
        else:
            self.no_target = False
            self.samples.append((now_ms, distance_cm))
            self.trend = PRX_trend(list(self.samples), now_ms)
            candidate = self._candidate(distance_cm)

        if candidate == self.level:
            self._pending, self._count = candidate, 0
        elif candidate == self._pending:
            self._count += 1
        else:
            self._pending, self._count = candidate, 1
        if candidate != self.level and self._count >= PRX_CONFIRM_SAMPLES:
            self.level = candidate
            self.state = PRXState(candidate)
            self._pending, self._count = candidate, 0
        return self.level

    def update(self, distance_cm, now_ms, read_status=RTE_READ_NO_TARGET):
        """Feed one sample; returns the current level.

        ``read_status`` is the RTE read status (VALID, NO_TARGET or FAULT). FAULT holds the
        level until PRX_FAULT_CONFIRM_MS of fault readings confirm it; NO_TARGET (invalid
        distance, no fault) debounces to level 0 through the same confirmation as any distance.
        """
        return self._transition(distance_cm, now_ms, read_status)


def PRX_vStep(prx, now_ms):
    """Read the sensor through the RTE, update ``prx`` and publish distance and level signals."""
    distance = RTE_u16GetDistanceCm()
    level = prx.update(distance, now_ms, RTE_u8GetDistanceReadStatus())
    RTE_vWriteDistanceCm(distance)
    RTE_vWriteAlertLevel(level)
    return level
