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
"""

from rte import (RTE_DISTANCE_INVALID, RTE_READ_FAULT, RTE_READ_NO_TARGET, RTE_READ_VALID,
                 RTE_u16GetDistanceCm, RTE_u8GetDistanceReadStatus, RTE_vWriteAlertLevel,
                 RTE_vWriteDistanceCm)

PRX_THRESHOLDS_CM = ((30, 3), (80, 2), (150, 1))   # (max distance, level), most severe first
PRX_CONFIRM_SAMPLES = 3
PRX_HYSTERESIS_CM = 5
PRX_FAULT_CONFIRM_MS = 3000


def PRX_u8LevelForDistance(distance_cm):
    """Raw level for a distance, without hysteresis or debounce (boundaries are inclusive)."""
    for limit, level in PRX_THRESHOLDS_CM:
        if distance_cm <= limit:
            return level
    return 0


class PRX:
    def __init__(self):
        self.level = 0
        self.fault = False
        self.no_target = False
        self._pending = 0
        self._count = 0
        self._fault_since = None

    def _candidate(self, distance_cm):
        raw = PRX_u8LevelForDistance(distance_cm)
        if raw >= self.level:
            return raw
        # Leaving the current level needs the distance to clear the threshold by the hysteresis.
        return min(self.level, PRX_u8LevelForDistance(distance_cm - PRX_HYSTERESIS_CM))

    def update(self, distance_cm, now_ms, read_status=RTE_READ_NO_TARGET):
        """Feed one sample; returns the current level.

        ``read_status`` is the RTE read status (VALID, NO_TARGET or FAULT). FAULT holds the
        level until PRX_FAULT_CONFIRM_MS of fault readings confirm it; NO_TARGET (invalid
        distance, no fault) debounces to level 0 through the same confirmation as any distance.
        """
        if read_status == RTE_READ_FAULT:
            if self._fault_since is None:
                self._fault_since = now_ms
            if now_ms - self._fault_since >= PRX_FAULT_CONFIRM_MS:
                self.fault = True
            self.no_target = False
            return self.level

        self._fault_since = None
        self.fault = False

        if distance_cm == RTE_DISTANCE_INVALID:
            self.no_target = True
            candidate = 0
        else:
            self.no_target = False
            candidate = self._candidate(distance_cm)

        if candidate == self.level:
            self._pending, self._count = candidate, 0
        elif candidate == self._pending:
            self._count += 1
        else:
            self._pending, self._count = candidate, 1
        if candidate != self.level and self._count >= PRX_CONFIRM_SAMPLES:
            self.level = candidate
            self._pending, self._count = candidate, 0
        return self.level


def PRX_vStep(prx, now_ms):
    """Read the sensor through the RTE, update ``prx`` and publish distance and level signals."""
    distance = RTE_u16GetDistanceCm()
    level = prx.update(distance, now_ms, RTE_u8GetDistanceReadStatus())
    RTE_vWriteDistanceCm(distance)
    RTE_vWriteAlertLevel(level)
    return level
