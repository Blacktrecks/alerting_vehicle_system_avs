# Requirements and Traceability — AVS (Alerting Vehicle System)

This document lists the functional requirements of the Alerting Vehicle System and traces each one to the module, state machine, and tests that implement it.

## Functional Requirements

### FR-01: Proximity Detection
**Requirement:** The system shall detect object distance and classify it into four levels: CLEAR (>150 cm), CAUTION (≤150 cm), WARNING (≤80 cm), DANGER (≤30 cm).

**Module:** PRX (`app/prx.py`)  
**State Machine:** `PRXState` — CLEAR, CAUTION, WARNING, DANGER, SENSOR_FAULT  
**Tests:** `tests/test_app.py::ProximityTests`, `mcd.test` (79 tests)  
**Traceability:** Distance thresholds in `PRX_CAUTION_CM`, `PRX_WARNING_CM`, `PRX_DANGER_CM`; transitions in `_transition()`.

### FR-02: Impact Detection
**Requirement:** The system shall detect impacts by counting vibration edges: 6 edges within 2 s confirms an impact, followed by a 3 s lockout.

**Module:** IMP (`app/imp.py`)  
**State Machine:** `IMPState` — IDLE, COUNTING, IMPACT_HELD, LOCKOUT  
**Tests:** `tests/test_app.py::ImpactTests`, `mcd.test`  
**Traceability:** Edge threshold `IMP_EDGES_THRESHOLD=6`, window `IMP_WINDOW_MS=2000`, lockout `IMP_LOCKOUT_MS=3000`; transitions in `_transition()`.

### FR-03: Local Alert Output
**Requirement:** The system shall drive buzzer and LED patterns according to proximity level: level 1 = 200 ms on / 800 ms off, level 2 = 200 ms on / 300 ms off, level 3 = continuous.

**Module:** ALR (`app/alr.py`)  
**State Machine:** `ALRLocalState` — OFF, PATTERN_L1, PATTERN_L2, STEADY_L3  
**Tests:** `tests/test_app.py::AlertPatternTests`  
**Traceability:** Patterns in `ALR_LEVEL_PATTERNS_MS`; transitions in `_transition_local()`.

### FR-04: Impact Alert Output
**Requirement:** The system shall sound a continuous buzzer and flash the LED rapidly for 2 s after an impact is confirmed.

**Module:** ALR (`app/alr.py`)  
**State Machine:** `ALRImpactState` — IDLE, ACTIVE  
**Tests:** `tests/test_app.py::AlertPatternTests`  
**Traceability:** Duration `ALR_IMPACT_BUZZER_MS=2000`, LED toggle `ALR_IMPACT_LED_TOGGLE_MS=100`; transitions in `_transition_impact()`.

### FR-05: Remote Alert Handling
**Requirement:** The system shall receive alerts from other nodes over Zigbee and Meshtastic radios, beep twice for new or escalated alerts, and hold the LED on for 2.5× the sender period (zigbee 2.5 s, mesh 12.5 s).

**Module:** ALR (`app/alr.py`)  
**State Machine:** `ALRRemoteState` — IDLE, BEEPING, LED_HOLD  
**Tests:** `tests/test_app.py::AlertManagerTests`, `tests/test_web.py::SimulationApiTests`  
**Traceability:** Beep pattern `ALR_REMOTE_BEEP_MS=150`, hold times `ALR_REMOTE_HOLD_MS`; transitions in `_transition_remote()`.

### FR-06: Alert Deduplication
**Requirement:** The same (node, kind, level) alert seen within 2 s on both radios shall count as one alert: no history entry, no beep.

**Module:** ALR (`app/alr.py`)  
**State Machine:** None (deduplication is a guard in `on_remote()`)  
**Tests:** `tests/test_app.py::AlertManagerTests::test_dedup_window`  
**Traceability:** Window `ALR_DEDUP_WINDOW_MS=2000`; check in `on_remote()`.

### FR-07: Radio Alert Transmission
**Requirement:** The system shall send radio alerts while level ≥ 2 or an impact is active, Zigbee at most once per 1 s and Meshtastic at most once per 5 s.

**Module:** ALR (`app/alr.py`)  
**State Machine:** None (transmission is a side effect of `update()`)  
**Tests:** `tests/test_app.py::AlertManagerTests`  
**Traceability:** Periods `ALR_TX_PERIOD_MS={"zigbee": 1000, "mesh": 5000}`; logic in `update()`.

### FR-08: Sensor Fault Detection
**Requirement:** The system shall detect sensor faults (invalid distance readings) and enter a SENSOR_FAULT state until the sensor recovers.

**Module:** PRX (`app/prx.py`)  
**State Machine:** `PRXState` — SENSOR_FAULT  
**Tests:** `tests/test_app.py::ProximityTests`  
**Traceability:** Fault check in `_transition()`; recovery when valid sample arrives.

### FR-09: 60 s Status Report
**Requirement:** The system shall publish a status report every 60 s with sample counts, max level, min distance, impact count, sensor faults, and TX/RX per radio.

**Module:** RPT (`app/rpt.py`)  
**State Machine:** `RPTState` — COLLECTING, REPORTED  
**Tests:** `tests/test_app.py::NodeStepTests::test_report_is_published_on_the_60s_tick`  
**Traceability:** Report fields in `snapshot()`; 60 s tick check in `node.py`.

### FR-10: Runtime Thread Lifecycle
**Requirement:** The system shall run a single background thread that executes PRX → IMP → ALR → RPT every 100 ms, and force buzzer and LED off when the thread stops.

**Module:** NODE (`app/node.py`)  
**State Machine:** None (orchestrator)  
**Tests:** `tests/test_app.py::NodeStepTests`  
**Traceability:** Thread start/stop in `NODE_vStart()` / `NODE_vStop()`; shutdown in `_loop()`.

### FR-11: Hardware Test Jobs
**Requirement:** The system shall support hardware test jobs (buzzer pulse, LED pulse, ultrasonic burst, vibration watch, radio loopback) executed as generators advanced one step per runtime tick.

**Module:** JOBS (`app/jobs.py`)  
**State Machine:** None (generators, not state machines)  
**Tests:** `tests/test_app.py::JobTests`  
**Traceability:** Job registry `JOBS`; generators in each job function.

### FR-12: Demo Sequence
**Requirement:** The system shall support a five-step demo sequence (approach → warning → danger → impact → clear) that injects values and checks results, only while sensors are simulated.

**Module:** DEMO (`app/demo.py`)  
**State Machine:** None (generator sequence)  
**Tests:** `tests/test_app.py::DemoTests`  
**Traceability:** Steps in `DEMO_STEPS`; injection via `SIM_bSetDistanceCm()` and `SIM_bInjectVibrationEdges()`.

### FR-13: Warning Only (Safety Constraint)
**Requirement:** The system shall only warn the driver; it shall never apply brakes or cut engine power.

**Module:** All (safety constraint, not a feature)  
**State Machine:** None  
**Tests:** Code review; no brake/engine control in any module.  
**Traceability:** AGENTS.md rule "warning only (never brakes or engine)".

### FR-14: Simulation Labeling
**Requirement:** Anything simulated shall be labelled SIMULATED in the UI and logs.

**Module:** Web UI (`web/`), RTE simulation layer (`rte/sim_support.py`)  
**State Machine:** None  
**Tests:** `tests/test_web.py`  
**Traceability:** `SIM_bSensorsSimulated()` check; UI badges in templates.

## Non-Functional Requirements

### NFR-01: Real-Time Performance
**Requirement:** The runtime thread shall complete one step (PRX → IMP → ALR → RPT) in under 10 ms to maintain the 100 ms cadence.

**Verification:** `diag.DIAG_vRecordStepTime()` measures step duration; dashboard shows average.

### NFR-02: No New Dependencies
**Requirement:** The application shall not add new Python packages beyond those already in `requirements.txt`.

**Verification:** `requirements.txt` unchanged; state machines use only `enum.IntEnum` from the standard library.

### NFR-03: Test Coverage
**Requirement:** All state machine transitions shall be covered by tests; all existing tests shall pass unchanged.

**Verification:** `tests/test_state_machines.py` (new); 484 Django tests + 79 MCD tests + 81 RTE tests all pass.

### NFR-04: Layer Rules
**Requirement:** The application layer (`app/`) shall use only the RTE API (`rte/`), never the BSW functions directly.

**Verification:** `tests/test_layers.py::LayerRuleTests` checks for forbidden prefixes (PCS_, IOC_, US_, USB_, TIM_, SCHED_).

## Traceability Matrix

| Requirement | Module | State Machine | Tests |
|-------------|--------|---------------|-------|
| FR-01 | PRX | PRXState | test_app.py::ProximityTests, mcd.test |
| FR-02 | IMP | IMPState | test_app.py::ImpactTests, mcd.test |
| FR-03 | ALR | ALRLocalState | test_app.py::AlertPatternTests |
| FR-04 | ALR | ALRImpactState | test_app.py::AlertPatternTests |
| FR-05 | ALR | ALRRemoteState | test_app.py::AlertManagerTests, test_web.py |
| FR-06 | ALR | (guard) | test_app.py::AlertManagerTests |
| FR-07 | ALR | (side effect) | test_app.py::AlertManagerTests |
| FR-08 | PRX | PRXState::SENSOR_FAULT | test_app.py::ProximityTests |
| FR-09 | RPT | RPTState | test_app.py::NodeStepTests |
| FR-10 | NODE | (orchestrator) | test_app.py::NodeStepTests |
| FR-11 | JOBS | (generators) | test_app.py::JobTests |
| FR-12 | DEMO | (generator sequence) | test_app.py::DemoTests |
| FR-13 | All | (safety constraint) | Code review |
| FR-14 | Web, RTE | (labeling) | test_web.py |

## State Machine Tests

See `tests/test_state_machines.py` for tests that verify:
- Initial state of each machine
- Transitions follow the documented guards
- Unreachable states are not reachable
- State machines do not change behaviour (all old tests pass)