# Phase 3D · AVS demonstration and verification

28 December 2026 · feature/avs-finalization

**Software and SIMULATED walkthrough verified. Supervised physical hybrid acceptance remains open.** No new physical trial, RF configuration change, firmware operation or GPIO actuation was performed. [Phase 3C](PHASE_3C_REPORT.md) remains the evidence for prior broadcast delivery. The earlier [verified callback screenshot](screenshots/phase3c/dual-verified.png) belongs to that run.

## Run and inspect

Run `./scripts/start-avs.sh simulation 8034` and open http://127.0.0.1:8034/. The default port 8033 already had a Python listener during validation. It was left running. The 8034 launcher smoke test observed a valid sample, all three simulation flags and SIMULATED output. Vehicle Network, Radio Lab, Leaflet JS and the network API responded with HTTP 200. SIGINT exited with code 0.

See the [final demo](FINAL_DEMO_SCRIPT.md), [profile commands and SSH forwarding](RUN_PROFILES.md), [HMI](HMI_DESIGN.md), [vehicle model](VEHICLE_NETWORK.md), [hybrid procedure](HYBRID_DEMONSTRATION.md) and [traceability matrix](REQUIREMENTS_TRACEABILITY.md).

## Implementation

| Area | Changes |
| --- | --- |
| Driver and Overview | Independent remote hazard and expiry, front range and sample age, impact, command source, radio health, uptime, recent range and event counts |
| Vehicle Network | New /network/ and /api/network/, sim/network.py and sim/vehicles.py. Four separate identities, display names, explicit demo positions, local Leaflet and schematic |
| Radio Lab | Existing /radio/ and /api/radio-lab/. sim/supervision.py, sim/radio_lab.py, sdc/radio_pair.py and sdc/pair_monitor.py reuse both sessions and the receiver correlation path. Broadcast default, direct option, measured trial statistics and one confirmation per send |
| Simulation Studio | /simulation/ drives existing inputs with ten scenarios. The virtual link control affects V2 or V3 only. app/alr.py now recognizes a simulated same-source CLEAR |
| Event Center | New /events/ and web/timeline.py. Filtered browser CSV and up to 240 retained observations from runtime, vehicle and pair records |
| Engineering | Shared chart, lab wiring reference, step and revision diagnostics, academic validation, Settings preferences and restart guidance |
| Lifecycle | scripts/start-avs.sh and the existing owner queue. No second hardware runtime or new RTE functions. Extra state fields use /api/state/?instruments=1 to preserve the original schema |

The Event Center samples USB and lifecycle changes when the network snapshot is requested. Brief transitions between observations can be missed. Its retained counts include both ends of a trial. Radio Lab instead correlates rows by trial ID and divides received trials by submissions still represented in the 60-row window. Pending submissions are in that denominator. Latency uses observed successful callbacks only. Receiver timestamps and host delays do not establish automotive timing guarantees.

## Software evidence

From the repository root with the project virtual environment, MCD_SIMULATE=1, MCD_HW_TESTS=0 and DJANGO_DEBUG=1. Node was available through the existing /tmp/avs-node wrapper.

| Command | Observed |
| --- | --- |
| python -m mcd.test | 79 run, 4 skipped, no failures |
| python -m rte.test | 81 passed |
| python manage.py test | 546 run, 5 skipped, no failures |
| python manage.py check | No issues |
| node --test tests/*.js | 5 files passed |
| node --check on each project script and local Leaflet | Passed |
| bash -n scripts/start-avs.sh | Passed |
| python scripts/phase3d_screenshots.py | Firefox 157, 10 scenario outcomes checked, 21 PNGs |

The screenshot harness starts an isolated SIMULATED worker and a temporary Firefox profile. It checks document width at 390×844, 800×480, 1280×800 and 1920×1080, and checks Driver Mode height. Engineering pages can scroll vertically. [All screenshots](screenshots/phase3d/) are SIMULATED. Examples include [CLEAR](screenshots/phase3d/driver-clear-800x480.png), [CAUTION](screenshots/phase3d/driver-caution-800x480.png), [DANGER](screenshots/phase3d/driver-danger-800x480.png), [remote warning](screenshots/phase3d/driver-remote-800x480.png), [no data](screenshots/phase3d/driver-no-data-800x480.png), [map](screenshots/phase3d/map-1280x800.png) and [schematic](screenshots/phase3d/network-1280x800.png). The map capture uses the offline grid. External tile loading was not exercised. Diagnostics shows the checked-out revision at capture time, before the remaining local commits.

Initial checks exposed a delayed color change, exact state schema regressions and a virtual CLEAR that retained the previous warning. The final runs checked corrected behavior. The simulated radio loss and recovery sequence observed V2 offline then available while V3 stayed available. The remote hazard scenario showed 300 cm local CLEAR and remote L3. The next clearing sequence finished at L0.

## Open physical questions

The Phase 3C logs distinguish USB enumeration from successful protocol handshakes. Review of sdc/meshtastic_link.py found independent retry workers, identity checks and exponential backoff. The software recovery tests passed. The cause of intermittent XIAO silence remains unknown. No direct-address retest or positive routing ACK was obtained. No automated fallback changes the requested address mode.

The physical launcher checks record presence and operator attestation only. Independent electrical, range, actuator and shutdown measurements remain necessary. One XBee cannot demonstrate peer delivery. For the next supervised run collect fresh timestamped sender, receiver, HMAC, CLEAR and expiry evidence using the [hybrid checklist](HYBRID_DEMONSTRATION.md).
