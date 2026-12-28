# Demonstration release readiness · 28 December 2026

**Phase 3E is ready for the local SIMULATED presentation. Physical acceptance remains open.** Use the [final walkthrough](FINAL_DEMO_SCRIPT.md), [profile and fallback commands](RUN_PROFILES.md#local-release-and-fallback) and [Phase 3E evidence](PHASE_3E_REPORT.md). The software feature freeze is in effect.

| Verification | Release decision |
| --- | --- |
| Automated software | The MCD, RTE, Django and JavaScript suites passed with hardware-only or environment-dependent skips recorded in the report. |
| Browser | Firefox exercised Live Experience in Simulation. The expanded presentation layout passed. Native fullscreen and touch input require the target display. |
| Hybrid with mocked radios | Session continuity, retained reception and the absence of physical send calls passed in tests. No new physical trial was performed. |
| Prior physical evidence | [Phase 3C](PHASE_3C_REPORT.md) verified private broadcast text, signed alerts and CLEAR in both directions. Direct addressing returned NO_CHANNEL. |
| Current bench | **RF trial blocked.** Fresh independent frequency observations are still missing. Follow the [supervised procedure](HYBRID_DEMONSTRATION.md) only after the prerequisites are met. GPIO remains unverified. |

## Manual acceptance checklist

- [ ] Check the branch, free port, Running, SIMULATED sensors and both SIMULATED links. Reset and wait for a valid 300 cm sample.
- [ ] Run the twelve stages. Confirm classification, impact priority, commanded outputs, pending submission, validated receipt on B, signed CLEAR and recovery.
- [ ] Pause after receipt and verify expiry. Check Studio handoff, Reset and the offline map. Check Present and Exit on the actual touchscreen and projector.
- [ ] Complete the [ordered bench checklist](BREADBOARD_ACCEPTANCE_CHECKLIST.md) before physical input or output tests. Record divider, vibration, measured range and shutdown evidence separately.
- [ ] Verify authorized dual-radio reception and signing independently in each direction. With one XBee only the serial interface can be tested. Confirm service startup and shutdown on the accepted assembly.

## Startup review

- The development command binds loopback and uses `--noreload` for one process. It forces simulation, disables physical tests and GPIO, and selects simulated radios. Confirm the labels before presenting. For the separate hybrid demonstration use [the Hybrid protocol](HYBRID_DEMONSTRATION.md).
- Both shell scripts passed `bash -n`. The current checkout lacks execute bits on the installer and kiosk script. Invoke a script through Bash if needed during later authorized deployment. The kiosk unit already uses `/bin/bash`. The installer enables and starts units immediately. Do not run it for this demo.
- The installer resolves the repository, invoking user and home, and expects `.venv/bin/python` and `.env`. These paths and `manage.py` exist. Both substituted service templates passed `systemd-analyze verify` on temporary copies. No unit was installed, enabled or started. The service binds all interfaces and reads its own environment. Review exposure, authentication, GPIO settings and static assets before deployment.
- The optional kiosk checks Chromium-family executables and waits for the dashboard on port 8000. Chromium, curl and xset were found. The script proceeds after its retry loop even if the server never responds. Graphical login, X authority, fullscreen behavior, startup timing and touch input still require Pi acceptance.

## Requirements and evidence

The [release matrix](REQUIREMENTS_TRACEABILITY.md) records current results. The table below links earlier supporting evidence. L2 groups the system requirements and hardware assumptions. Confirm grading terminology against the course rubric.

| Lab and scope | Documentation and source | Tests and browser evidence |
| --- | --- | --- |
| L2 · inputs, warning outputs and hardware constraints | [Mapping](GPIO_PIN_MAPPING.md), [configuration](../mcd/config.py) | [Integration checks](../tests/test_phase1_5.py), [Hardware Lab](screenshots/phase2_5/hardware-lab-1280x800.png) |
| L3 · layered software and data flow | [Architecture](architecture.md), [IOC](../ioc/__init__.py), [scheduler](../sched/__init__.py) | [Layer checks](../tests/test_layers.py), [Overview](screenshots/phase2_5/engineering-overview-1280x800.png) |
| L4 · driver interfaces | [Integration](HARDWARE_INTEGRATION.md), [GPIO](../mcd/pcs.py), [ranging](../mcd/ultrasonic.py) | [MCD tests](../mcd/test.py), [configuration](screenshots/phase2_5/settings-1280x800.png) |
| L5 · runtime environment contract | [API tables](rte_api.md), [RTE](../rte/__init__.py) | [RTE unit suite](../rte/test.py), [Validation](screenshots/phase2_5/validation-1280x800.png) |
| L6 · application behavior | [State machines](ALERT_STATE_MACHINES.md), [worker](../app/node.py), [demo](../app/demo.py) | [Application](../tests/test_app.py), [reset](../tests/test_phase2_5.py), [five steps](screenshots/phase2_5/simulation-1280x800.png) |

## Radio status and remaining gates

| Indicator | Evidence required |
| --- | --- |
| SIMULATED LINK | An open software link. Simulation takes priority even if a USB path exists. |
| USB CONNECTED | Local owned serial session and present USB path. A serial opening alone cannot establish protocol or peer readiness. |
| PROTOCOL READY | Local LoRa Meshtastic handshake. TCP sessions do not imply USB ownership. |
| RF BLOCKED | No physical submission is currently authorized. Check both sessions, settings and the one-use release. |
| RF VERIFIED | Fresh matching decoded callback from the intended receiving USB session. Broadcast reception does not establish direct delivery or an ACK. |

See the [prior USB inventory](HARDWARE_INVENTORY.md) and [breadboard checklist](BREADBOARD_ACCEPTANCE_CHECKLIST.md). Wiring, ECHO protection, physical sensor accuracy and response, LED and buzzer operation, Zigbee serial verification, direct messages, sustained radio stability and service boot and shutdown remain open.
