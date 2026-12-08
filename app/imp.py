"""IMP: impact detection from vibration edges.

An impact is declared when at least IMP_MIN_EDGES edges occur within IMP_WINDOW_MS. After a
declaration a lockout of IMP_LOCKOUT_MS ignores further edges. The impact flag stays 1 for
IMP_HOLD_MS so that ALR and the dashboard can see it.

``IMP`` is pure logic; ``IMP_vStep`` is the thin RTE wrapper.

State machine: IDLE, COUNTING (edges inside the window), IMPACT_HELD (flag 1 for IMP_HOLD_MS),
LOCKOUT (further edges ignored until IMP_LOCKOUT_MS after the declaration).
"""

from enum import IntEnum

from rte import RTE_u16GetVibrationEdges, RTE_vWriteImpact

IMP_MIN_EDGES = 3
IMP_WINDOW_MS = 300
IMP_LOCKOUT_MS = 3000
IMP_HOLD_MS = 2000


class IMPState(IntEnum):
    """Explicit state machine for the impact module."""
    IDLE = 0
    COUNTING = 1
    IMPACT_HELD = 2
    LOCKOUT = 3


class IMP:
    def __init__(self):
        self._events = []            # (time_ms, edge count)
        self._declared_at = None
        self.state = IMPState.IDLE
        self.total = 0
        self.edges_total = 0

    def _transition(self, edges, now_ms):
        """Switch-case state machine: one branch per state, explicit time argument."""
        # Lockout and hold are checked first: they apply regardless of the counting state.
        if self._declared_at is not None:
            elapsed = now_ms - self._declared_at
            if elapsed >= IMP_LOCKOUT_MS:
                # Lockout expired: clear everything, back to IDLE.
                self._declared_at = None
                self._events.clear()
                self.state = IMPState.IDLE
            elif elapsed >= IMP_HOLD_MS:
                # Hold expired, still in lockout.
                self.state = IMPState.LOCKOUT
            else:
                # Still held or in lockout: ignore edges.
                self._events.clear()
                if self.state != IMPState.IMPACT_HELD:
                    self.state = IMPState.LOCKOUT
                return False

        match self.state:
            case IMPState.LOCKOUT:
                # Entry action: further edges ignored. The lockout check at the top of
                # _transition handles the expiry; this branch just returns False.
                return False

            case IMPState.IMPACT_HELD:
                # Entry action: impact flag 1. The lockout/hold check at the top handles
                # the expiry; this branch just returns False.
                return False

            case IMPState.COUNTING:
                # Entry action: edges accumulated inside the window. Declares when the count
                # reaches IMP_MIN_EDGES; drops back to IDLE when the window empties.
                if edges > 0:
                    self._events.append((now_ms, edges))
                self._events = [(t, n) for t, n in self._events if now_ms - t <= IMP_WINDOW_MS]
                if sum(n for _, n in self._events) >= IMP_MIN_EDGES:
                    # Declaration: enter IMPACT_HELD (flag 1), then LOCKOUT.
                    self._events.clear()
                    self._declared_at = now_ms
                    self.total += 1
                    self.state = IMPState.IMPACT_HELD
                    return True
                if not self._events:
                    self.state = IMPState.IDLE
                return False

            case IMPState.IDLE:
                # Entry action: no edges counted yet. Starts counting on the first edge.
                if edges > 0:
                    self._events.append((now_ms, edges))
                    self.state = IMPState.COUNTING
                    # Check count immediately: a single burst can declare in one step.
                    self._events = [(t, n) for t, n in self._events if now_ms - t <= IMP_WINDOW_MS]
                    if sum(n for _, n in self._events) >= IMP_MIN_EDGES:
                        self._events.clear()
                        self._declared_at = now_ms
                        self.total += 1
                        self.state = IMPState.IMPACT_HELD
                        return True
                return False

            case _:
                raise AssertionError("unreachable IMP state: %r" % self.state)

    def update(self, edges, now_ms):
        """Feed the edges counted since the previous call; True only at the moment of declaration."""
        self.edges_total += edges
        return self._transition(edges, now_ms)

    def active(self, now_ms):
        """True while the impact flag is held."""
        return self._declared_at is not None and now_ms - self._declared_at < IMP_HOLD_MS


def IMP_vStep(imp, now_ms):
    """Read vibration edges through the RTE, update ``imp`` and publish the impact signal.

    Returns True when a new impact was declared in this step.
    """
    declared = imp.update(RTE_u16GetVibrationEdges(), now_ms)
    RTE_vWriteImpact(1 if imp.active(now_ms) else 0)
    return declared
