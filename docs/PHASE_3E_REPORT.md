# Phase 3E · Live Experience and software feature freeze

28 December 2026 · `feature/avs-live-experience` · baseline `32a83c3`

**Software verified in Simulation. Hybrid isolation verified with mocked radios. Physical acceptance remains open.** AVS is a warning-only embedded laboratory prototype. Phase 3E closes feature development. The owner amendment in [AGENTS.md](../AGENTS.md) limits subsequent work to hardware integration, defect correction, validation and academic documentation.

[Guided run at 2×](screenshots/phase3e/guided-2x.mp4) · [Screenshots](screenshots/phase3e/) · [Presentation steps](FINAL_DEMO_SCRIPT.md) · [Requirements](REQUIREMENTS_TRACEABILITY.md)

## Local release history

The recovered checkout was clean at `70d2d92`. The new branch includes the original Phase 3E commits for staged simulation (`8af140c`), playback (`191ee54`), frontend integration (`89efc4b`) and evidence (`70d2d92`). The earlier `feature/avs-finalization` branch remains there. Both the annotated local tag `avs-phase-3d2-stable` and fallback branch `stable/avs-phase-3d2` resolve to `32a83c3`. See [startup commands](RUN_PROFILES.md#local-release-and-fallback) and the [manual checklist](RELEASE_READINESS.md#manual-acceptance-checklist).

The final review reproduced an unintended restart when an outdated tab sent Play during an active sequence. Commit `ff6a6e3` rejects that request and a Step for another scenario with HTTP 409. Stop and Reset remain explicit shared actions. Commit `7b5f037` selects scenarios by name in Firefox and adds a repeatable verification path that preserves the historical images.

## Reproduce the checks

Use the installed project environment from the repository root. Start a single isolated worker on an unused loopback port. The original recording and screenshots used this command.

```bash
MCD_SIMULATE=1 MCD_RADIO_SIMULATE=1 MCD_GPIO_ENABLED=0 MCD_HW_TESTS=0 DJANGO_DEBUG=1 DASHBOARD_TOKEN='' .venv/bin/python manage.py runserver 127.0.0.1:8137 --noreload
```

Open `http://127.0.0.1:8137/live/` on the same host. The isolated test worker has no access token. Keep it local. For the standard authenticated setup use `./scripts/start-avs.sh simulation`, port 8033 and Settings → Access when configured. Follow [run profiles](RUN_PROFILES.md) if that port is in use. Stop only the worker you started with Ctrl+C.

Run tests in a clean shell without a forced radio override. Use Node on PATH. This host used the existing Node 24.22.3 wrapper at `/tmp/avs-node/node`. It is a test tool only.

```bash
export PATH="$PWD/.venv/bin:$PATH"
export MCD_SIMULATE=1 MCD_HW_TESTS=0 DJANGO_DEBUG=1
python manage.py check
python -m mcd.test
python -m rte.test
python manage.py test -v 2
node --test tests/*.js
for f in web/static/web/js/*.js web/static/live/*.js; do node --check "$f" || exit 1; done
DASHBOARD_TOKEN='' python scripts/phase3d_screenshots.py --live
```

The last command needs Firefox and access to local loopback sockets. It starts and stops its own SIMULATED worker on an ephemeral port with a temporary reduced-motion profile. Run it separately from the interactive demo. Omitting `--live` invokes the older screenshot workflow.

| Check | Result |
| --- | --- |
| Django configuration and project JS syntax | Passed |
| MCD | 79 run, 4 skipped, no failures |
| L5 RTE | 81 passed, including documentation agreement |
| Full Django discovery | 559 run in 21.109 s, 5 skipped, no failures |
| Node | All six JS test files passed |
| Focused coverage | [Python](../tests/test_phase3e.py) and [packet display](../tests/test_phase3e.js) |

Counts overlap across suites. Django skipped the four physical MCD checks and one test requiring non-simulated sensors. The RTE run also emitted a non-failing `swigvarlink` deprecation warning.

## Integration and timing

The [Live Experience](../web/templates/live/experience.html) route shares navigation, status polling, access controls and the Vehicle Network template. The shared input sequence in [web/playback.py](../web/playback.py) advances on the existing node owner before each acquisition. The controller queues commands through `node.execute`. No second runtime, hardware owner, JavaScript scenario clock, framework or build step was added. The 26 L5 functions, their tests and API tables are unchanged.

`GET /api/live/` combines instrument state, playback, vehicle overlays and up to 24 pair events. Studio requests `?studio=1` to omit the pair history. `POST /api/live/` uses the existing token and CSRF controls. The actions are play, pause, resume, step, stop, reset and speed. Only simulated sensors and outputs allow these actions. The map receives the guided remote level as an additional field. Historical packets remain available after reset.

- Play establishes a neutral baseline and starts the chosen sequence. The owner excludes competing test jobs. The guided run uses the PRX limits and the configured IMP edge count. An unsupported injection fails visibly.
- Pause freezes scripted input changes. Step completes a partially traversed range or advances to the next stage. Resume continues from that stage. Manual stimulus changes stop the sequence. Stop retains inputs, cancels any pending staged frame and leaves evidence intact. Reset re-establishes the 300 cm baseline and drops guided receiver state. The next acquisition supplies a fresh reading.
- Playback scales simulated time by 0.5×, 1×, 2× or 4×. The closing rate changes scripted distance only. Physical polling, PRX confirmation, impact holds, message expiry, authentication, RF timing and supervision continue on their original clocks. A paused warning can therefore expire.
- The front sensor belongs to the Pi. A is its illustrative role. B has no independent front sensor. V2 and V3 are virtual senders. Independent map overlays and schematic road geometry are display aids. No real speed, steering or vehicle control is implemented.
- MCD and RTE are architectural illustrations. Other fields show the runtime sample, classification, packet evidence and alarm pattern. LED and buzzer values are commands without electrical feedback. The recording is silent.

## Communication and profiles

In Simulation the guided run records the confirmed impact. The existing Radio Lab sender signs a SIMULATED frame using the observed gap. A later stage injects those bytes into the disposable receiver and uses its normal validation. A valid receipt drives a separate instance of the application's alert manager for B's displayed warning. A signed CLEAR from A ends it. The simulated latency includes the intentional stage delay and any pause. It cannot characterize RF performance. The V2/V3 scenarios instead exercise the Pi's own receiving pipeline. A locally queued frame alone proves no receipt.

Submission, receiver callback, RF correlation, signature result and alarm are separate observations. A physical TX remains pending until evidence resolves it. Only the existing independent monitor can report RF VERIFIED. Invalid signatures, failures and timeouts convey no accepted warning. Unverified callbacks and routing acknowledgements are distinguishable in history. Open Event timeline & telemetry for timestamps and packet or trial IDs.

Hybrid keeps physical sessions independent. Automatic guidance pauses at WARNING for optional [supervised Radio Lab work](HYBRID_DEMONSTRATION.md). Resume continues the isolated SIMULATED pair. Controls never acquire an RF ticket. With mocked physical radios the tests observed ongoing reception while paused, preserved an active alert across local reset and verified no physical alert submission, trial send, transport injection or disconnect. Operator confirmation, observations, power checks, private channel checks, airtime restrictions, expiry and limits are unchanged.

Physical mode exposes read-only sensor state here. The board identity, connection and displayed position are independent. Changing a position never selects a profile. No physical transmission, GPIO activation, firmware operation, radio configuration change or takeover of a bench worker was performed.

## Final browser regression

Firefox 157.0 completed `--live` on the release branch with exit code 0. At 800×480 a 60 cm input moved the barrier and produced WARNING with zero transition time. Refresh preserved the paused clock. A Step in Studio was visible on return to Live Experience at 225 cm. Resume, Stop and Reset worked. Guided playback at 2× reached all twelve stages, including pending transmission and B’s verified signed impact. A pause held progression while the remote warning expired on real time. Resume delivered the signed CLEAR and the run finished at 300 cm. The harness also checked the 1280×800 desktop, 390×844 mobile frame, expanded presentation and exit at 1920×1080. All ten named Studio scenarios reached their expected results at 4×. Firefox printed channel shutdown messages during teardown after the assertions completed.

## Preserved browser evidence and observations

The original 13 screenshots and silent recording are unchanged from `70d2d92`. They cover the unchanged visual paths, including direct dragging and map fallback. The stale-tab correction is covered by the new automated regression. Headless Firefox used isolated profiles on the Pi. Chromium failed to complete navigation and supplied no verification evidence. The following observations came from Firefox against the SIMULATED worker.

| Exercise | Observation |
| --- | --- |
| Original scenarios | Normal driving, Approach obstacle, Critical proximity, Collision, Remote hazard, Hazard cleared, Radio loss, Radio recovery, Sensor unavailable and Multiple alerts completed at 4×. See [no echo](screenshots/phase3e/no-echo-800x480.png) and [multiple alerts](screenshots/phase3e/multiple-alerts-800x480.png). |
| Guided run | Observed all twelve stages. The 2× run moved from [300 cm](screenshots/phase3e/ready-1280x800.png) through confirmed caution, [warning](screenshots/phase3e/warning-800x480.png), danger, [impact](screenshots/phase3e/impact-800x480.png), frame preparation, [pending TX](screenshots/phase3e/pending-800x480.png), [validated receipt](screenshots/phase3e/signed-reception-800x480.png), B warning, signed clearance and [recovery](screenshots/phase3e/recovery-1280x800.png). |
| Direct interaction | A browser pointer dragged the barrier to 60 cm. PRX reported WARNING. A click selected B. V2 loss, recovery and DANGER injection produced a separate remote warning in Driver Mode. After 13 seconds that alarm had expired while local WARNING remained. |
| Shared session | Refreshed while paused at stage 3. Studio in a second window saw the same position. Step there produced 60 cm and stage 4 on Live Experience. Resume finished the sequence. |
| Map | Exercised Schematic, Offline grid, Fit Vehicles, Reset View and marker selection. Opt-in [online map](screenshots/phase3e/network-online-1280x800.png) loaded 12 tiles with attribution. A dispatched tile error restored the [offline grid](screenshots/phase3e/network-fallback-1280x800.png) with four markers. [B's warning](screenshots/phase3e/network-warning-800x480.png) remained visible while paused and reset removed the warning. |
| Layout | Checked all existing pages at 390×844, 800×480 and 1280×800. No horizontal document overflow or JS exceptions were observed. Checked [mobile impact](screenshots/phase3e/impact-390x844.png), touchscreen layout and [expanded presentation](screenshots/phase3e/presentation-1920x1080.png). The touchscreen map keeps playback in view. |
| Accessibility | In a second Firefox profile with reduced motion enabled, IMPACT remained visible with zero active animations, zero transition duration and no burst animation. |

The browser observed 100 recent local Live API requests with durations from 3 to 50 ms. The 50th and 95th sorted samples were 11 and 14 ms. Live polling waits 240 ms between responses during playback and 500 ms otherwise. Hidden pages skip polling. The 2× recording sampled 105 browser frames over about 21 seconds. The MP4 uses repeated frames for playback. This is a screen capture rate, not a graphics benchmark. The regular shell and the Live page have separate 120 KiB checks for first-party assets. Leaflet is bundled separately.

## Open acceptance

- Headless Firefox rejected native fullscreen in the original run. Expanded presentation and exit were exercised again. Native fullscreen remains unverified on the target display. The headless result alone does not establish an application defect. Verify native fullscreen, touch targets, acoustic output and display readability on the actual presentation setup. The mobile layout scrolls for detailed telemetry.
- The presentation uses synthetic positions and one front input. Map motion has its own demonstration clock. Short events can occur between polls. Consult the event history when a transient indicator has passed. No sustained frame-rate, power or long-duration soak result is claimed.
- Follow the [electrical acceptance checklist](BREADBOARD_ACCEPTANCE_CHECKLIST.md) before physical GPIO. Verify divider, output shutdown, vibration edges, ultrasonic spread and service lifecycle in order. With one XBee only serial verification is possible.
- Fresh independent frequency observations remain missing for the supervised bench run. Historical [Phase 3C broadcast results](PHASE_3C_REPORT.md) do not establish current acceptance. Direct delivery previously returned NO_CHANNEL. New bidirectional RF evidence and current-sample validation remain pending.
