# State Machines — AVS (Alerting Vehicle System)

Every application module has an explicit state enum and switch-case transitions. This document describes each machine, its states, transitions, and guards.

## PRX: Proximity Level Machine (`app/prx.py`)

**Enum:** `PRXState(IntEnum)`  
**States:** CLEAR (0), CAUTION (1), WARNING (2), DANGER (3), SENSOR_FAULT (4)

**Transitions:**
- CLEAR → CAUTION: distance ≤ 150 cm (valid sample)
- CAUTION → WARNING: distance ≤ 80 cm
- WARNING → DANGER: distance ≤ 30 cm
- Any state → SENSOR_FAULT: sensor invalid or fault detected
- SENSOR_FAULT → previous level: sensor recovered and valid

**Guards:**
- Distance thresholds are configurable (PRX_CAUTION_CM, PRX_WARNING_CM, PRX_DANGER_CM)
- Sensor validity checked before level transition
- Fault state persists until sensor recovers

## IMP: Impact Detection Machine (`app/imp.py`)

**Enum:** `IMPState(IntEnum)`  
**States:** IDLE (0), COUNTING (1), IMPACT_HELD (2), LOCKOUT (3)

**Transitions:**
- IDLE → COUNTING: first vibration edge detected
- COUNTING → IMPACT_HELD: 6 edges within 2 s window
- IMPACT_HELD → LOCKOUT: impact confirmed, start 3 s lockout
- LOCKOUT → IDLE: 3 s elapsed, ready for next impact

**Guards:**
- Edge count threshold: 6 edges (IMP_EDGES_THRESHOLD)
- Time window: 2000 ms (IMP_WINDOW_MS)
- Lockout duration: 3000 ms (IMP_LOCKOUT_MS)
- Edges during LOCKOUT are ignored (not remembered)

## ALR: Alert Output Machines (`app/alr.py`)

Three orthogonal state machines whose outputs are OR-ed:

### Local Level Machine
**Enum:** `ALRLocalState(IntEnum)`  
**States:** OFF (0), PATTERN_L1 (1), PATTERN_L2 (2), STEADY_L3 (3)

**Transitions:**
- OFF → PATTERN_L1: level 1
- PATTERN_L1 → PATTERN_L2: level 2
- PATTERN_L2 → STEADY_L3: level ≥ 3
- Any → OFF: level 0

**Output:** Buzzer/LED pattern (200 ms on / period off for L1/L2, continuous for L3)

### Impact Machine
**Enum:** `ALRImpactState(IntEnum)`  
**States:** IDLE (0), ACTIVE (1)

**Transitions:**
- IDLE → ACTIVE: rising edge of impact signal
- ACTIVE → IDLE: 2 s elapsed (ALR_IMPACT_BUZZER_MS)

**Output:** Continuous buzzer + rapid LED flashing for 2 s

### Remote Machine
**Enum:** `ALRRemoteState(IntEnum)`  
**States:** IDLE (0), BEEPING (1), LED_HOLD (2)

**Transitions:**
- IDLE → BEEPING: new remote alert or escalation
- BEEPING → LED_HOLD: 4 beeps completed (600 ms)
- LED_HOLD → IDLE: hold time expired (zigbee 2.5 s, mesh 12.5 s)

**Output:** Two short beeps + LED on for hold time

## RPT: Report Period Machine (`app/rpt.py`)

**Enum:** `RPTState(IntEnum)`  
**States:** COLLECTING (0), REPORTED (1)

**Transitions:**
- COLLECTING → REPORTED: snapshot published without reset
- REPORTED → COLLECTING: reset() called (new period starts)
- COLLECTING → COLLECTING: reset() called (counts cleared, stay collecting)

**Guards:**
- Counts are never frozen; dashboard reads snapshot() without reset
- Runtime resets on every 60 s tick (RTE_u8GetTick60s())

## NODE, JOBS, DEMO: Orchestrators

These modules coordinate the state machines above but do not have internal state to model:

- **NODE** (`app/node.py`): Runs PRX → IMP → ALR → RPT every 100 ms. Manages runtime thread lifecycle (start/stop). No state machine needed; it is a scheduler.
- **JOBS** (`app/jobs.py`): Hardware test jobs as generators advanced one step per tick. Each job is a sequence of steps, not a state machine. Jobs are refused in simulation if they need hardware.
- **DEMO** (`app/demo.py`): Five scripted steps (approach → warning → danger → impact → clear). A generator that injects values and checks results. Not a state machine; it is a test sequence.

## Design Principles

1. **Explicit states:** Every module with internal state has an IntEnum.
2. **Switch-case transitions:** Python 3.10+ `match/case` pattern for clarity.
3. **Bit-identical behaviour:** All existing tests pass unchanged (484 Django + 79 MCD + 81 RTE).
4. **No new dependencies:** State enums use only `enum.IntEnum` from the standard library.
5. **Unreachable states raise:** Each match block has a default case that raises AssertionError if an invalid state is reached.

## Testing

See `tests/test_state_machines.py` for tests that verify:
- Initial state is correct
- Transitions follow the documented guards
- Unreachable states are not reachable
- State machines do not change behaviour (all old tests pass)