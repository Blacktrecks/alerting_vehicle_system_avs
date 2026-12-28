# Requirements and evidence

PASS is scoped to the method in the row. See the [Phase 3E report](PHASE_3E_REPORT.md) for software runs and evidence boundaries.

| ID | Requirement and implementation | Method | Result | Evidence |
| --- | --- | --- | --- | --- |
| L2-01 | Warning-only use cases and operating profiles | Design review | PASS | [Walkthrough](FINAL_DEMO_SCRIPT.md) |
| L3-01 | Layer boundaries and single owner in app/node.py | Automated import and ownership tests | PASS | tests/test_layers.py, tests/test_ownership.py |
| L4-01 | Drivers and channel assignment in mcd and ioc | Software and mocked drivers | PASS | python -m mcd.test |
| L4-02 | Actual divider, sensor range and physical outputs | Meter and Pi bench checks | BLOCKED | [Acceptance record](BREADBOARD_ACCEPTANCE_CHECKLIST.md) |
| L5-01 | 26 public functions and matching tables | Unit and documentation tests | PASS | rte/test.py and [tables](rte_api.md) |
| L6-01 | Proximity, impact, expiry and CLEAR in app/prx.py, imp.py and alr.py | Automated and SIMULATED tests | PASS | tests/test_app.py, tests/test_phase3d.py |
| INT-01 | Physical private broadcast and signed alerts both directions | Independent receiver callbacks | PASS in Phase 3C | [Prior evidence](PHASE_3C_REPORT.md) |
| INT-02 | Direct addressing | Physical | FAIL in Phase 3C | NO_CHANNEL in both directions |
| INT-03 | Session limits, cancellation and signed sample | Mocked endpoints | PASS | tests/test_phase3d.py |
| INT-04 | Current simulated sensor event over physical RF | Supervised hybrid trial | NOT RUN | [Protocol](HYBRID_DEMONSTRATION.md) |
| INT-05 | Zigbee peer delivery | Physical | BLOCKED | Only one XBee |
| UI-01 | Driver states, engineering navigation and dimensions | SIMULATED Firefox | PASS | [Captures](screenshots/phase3d/) |
| UI-02 | L2–L6 warning path, impact priority, commanded outputs and shared playback | SIMULATED node and Firefox | PASS | [Guided run](screenshots/phase3e/guided-2x.mp4) |
| INT-06 | Staged signed A–B warning, clearance and expiry | SIMULATED transport and receiver | PASS | tests/test_phase3e.py |
| INT-07 | Hybrid playback isolation, remote hold and session continuity | Mocked radios | PASS with doubles | tests/test_phase3e.py and tests/test_phase2_5.py |
| UI-03 | Mobile, touchscreen, map fallback, reduced motion and expanded presentation | Firefox | PASS for tested layouts | [Captures](screenshots/phase3e/) |
| UI-04 | Native fullscreen and touch interaction on the target display | Physical presentation setup | OPEN | [Limitations](PHASE_3E_REPORT.md) |
| UI-05 | Refresh and switch pages without resetting a running or paused sequence | Firefox 157 and stale-tab regression | PASS | [Browser harness](../scripts/phase3d_screenshots.py) and [playback tests](../tests/test_phase3e.py) |

## Hardware architecture

```mermaid
flowchart LR
  Pi[Pi 5] -->|BCM23| US[HC-SR04]
  US -->|ECHO through divider| Echo[BCM24] --> Pi
  V[SW-420] -->|BCM22 and optional 25| Pi
  Pi -->|BCM17| NPN --> Buzzer
  Pi -->|BCM27 and resistor| LED
  Pi <--> X[USB XBee3]
  Pi <--> A[USB XIAO]
  Pi <--> B[USB Wireless Paper]
  A <-->|LoRa Meshtastic| B
```

## Software architecture

```mermaid
flowchart TD
  Web[Django views] -->|Requests| Owner[Node runtime]
  Owner --> App[PRX IMP ALR RPT]
  App --> RTE
  RTE --> IOC --> MCD
  RTE --> SDC --> MCD
  RTE --> Scheduler --> MCD
  Web -->|Owner dispatch| Sim[Simulation and pair diagnostics]
  Sim --> RTE
  Sim --> SDC
```

## Physical trial states

```mermaid
stateDiagram-v2
  [*] --> Blocked
  Blocked --> Ready: local review and matching configuration
  Ready --> Blocked: expiry, cancellation or mismatch
  Ready --> Submitted: one confirmed release
  Ready --> Failed: submission failure
  Submitted --> Verified: exact peer callback
  Submitted --> Timeout: 30 seconds
  Verified --> Blocked: recheck before next trial
  Failed --> Blocked
  Timeout --> Blocked
```

Routing ACK and NACK are parallel observations. The [hybrid sequence](HYBRID_DEMONSTRATION.md) shows the signed data path.
