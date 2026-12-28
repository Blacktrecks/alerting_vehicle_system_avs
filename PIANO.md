# Plan

## Phase 1.5 · 28 December 2026

- [x] [Software readiness](docs/PHASE_1_5_REPORT.md) verified in SIMULATED mode with 497 passes and five skips.
- [ ] [Physical acceptance](docs/BREADBOARD_ACCEPTANCE_CHECKLIST.md) blocked pending the board and electrical checks. Keep RF blocked.

## Phase 1 update · 28 December 2026

This update supersedes earlier board assumptions and task status. See [the report](docs/PHASE_1_REPORT.md).

- [x] T1 SIMULATED suite passed with 480 passes and five skips. Host package gaps remain documented.
- [x] T2 radio-only trial confirmed simultaneous USB protocol readiness for the XIAO S3 and Heltec Wireless Paper. GPIO and Zigbee were disabled.
- [ ] T3 RF blocked by differing primary channel metadata and unknown physical bands. Verify compatibility before any transmission. No peer receipt claimed.
- [ ] Resume wired acceptance and service checks after the teammate returns the hardware. Phase 2 may use the SIMULATED interface.

## G1 · Prompt 2 diagnostics backend (D1-D8) — done
*Done when:* Branch fix/prompt2-diagnostics has D1-D8 implemented, one commit per item, full suite green

- [-] **T1** D6: component test history, last 20 per node, in memory, with stale flag
  - check: test asserts a stale entry is marked and the API reports it; no new DB table
  - note: The prompt has no test-history item: Prompt 2 is D1-D8 (D6 = system info, D7 = query/export endpoints, D8 = token access control). My board tasks were numbered from an invented list. Replacing them with the real items.
- [x] **T2** D5: hardware test jobs run by the runtime thread
  - check: hardware jobs refused in simulation; tests green; committed
  - note: verified: 13 tests in tests/test_jobs.py green, full suite 425 OK (4 skipped), commit f1ffdee. Not verified on real hardware — everything ran in simulation.
- [-] **T3** D7: test history stale flag when a component is replaced _(needs T1)_
  - check: test asserts a stale entry is marked and the API reports it; no new DB table
  - note: Renumbered: D7 is the query and export endpoints, not a stale flag.
- [-] **T4** D8: silence detection (no log lines, no packets, no test result) _(needs T1)_
  - check: test asserts a run with no log lines and no ring entries is flagged WARN in /api/diagnostics/
  - note: Silence detection is not in Prompt 2; it belongs to the UI prompt (Logs tab). Not part of this goal.
- [-] **T5** D9: diagnostics export keys + read-only dashboard panel _(needs T1, T2)_
  - check: test asserts the export has the 7 keys and the dashboard shows the diagnostics panel (read-only, no DB write)
  - note: The diagnostics export keys are covered by the real D7 task; the dashboard panel is Prompt 3 (UI), not this goal.
- [x] **T6** Review the D5 diff against the prompt rules
  - check: review_diff on the D5 change: generator cannot block, no new DB table, additive API keys only
  - note: verified: see the report; commit 28fffea
- [x] **T7** D6: GET /api/system/ (versions, gpiochip, serial by-id, pins, step stats, redacted env)
  - check: test asserts /api/system/ reports versions, gpiochip label, serial by-id classification, pin table with live level, thread alive, steps and avg/max step time, mode, and that KEY/SECRET/TOKEN/PASSWORD 
    - evidence: commit `192f9e6`
- [x] **T8** D7: read-only query endpoints + exports (logs.txt/jsonl, packets.csv, sensors.csv, tests.json, bundle.zip)
  - check: test asserts each query endpoint and each export works, and that no export contains the HMAC key or the Django secret key (known values, searched as bytes)
    - evidence: commit `9524d0e`
- [x] **T9** D8: optional DASHBOARD_TOKEN for POST and exports
  - check: test asserts POST and export require DASHBOARD_TOKEN when set (constant-time compare, cookie), and behave as today when it is not; .env.example updated
    - evidence: commit `1020d56`
- [x] **T10** Document D1-D8 in docs/architecture.md and docs/testing.md
  - check: docs/architecture.md and docs/testing.md list the new endpoints and the mode switch; full suite green; committed per item
    - evidence: commit `d39450e`

## G2 · Prompt 3: tabbed dark-tech UI (Dashboard, Radio, Hardware, Logs, System) — done
*Done when:* Full suite green (446 + new UI tests), frontend under 120 KB total, screenshots at 800x480 / 390x844 / 1280x800 if a browser is available.

- [x] **T11** P3-A Shell and tokens: icon rail with 5 tabs as real routes, top bar mode pill + LoRa/Zigbee chips + heartbeat dot + Stop all
  - check: Test: each tab route renders; no Romanian words in templates/JS/CSS; frontend total under 120 KB.
  - note: verified: base.html has the 5 tab routes, mode pill, LoRa/Zigbee chips, heartbeat, Stop all; tests/test_ui.py checks them (9 green)
- [x] **T12** P3-B Dashboard tab: state banner, big distance, proximity bar, trend, 30 s sparkline, outputs, remote alerts, last log lines, demo drawer, connection-lost handl
  - check: Test: state-priority helper picks the highest priority; dashboard renders at 800x480 without scrolling; ids used by tests kept.
  - note: verified: banner + priority function + sparkline + demo drawer + connection-lost grey-out; tests/test_ui.py 11 green, full suite 466 OK, commit adbf323
- [x] **T13** P3-C Radio tab: Messages sub-tab (live table, filters, detail sheet, send test, packets.csv) + Devices sub-tab
  - check: Test: packets table rows and result badges from /api/packets/; filters and detail sheet; send test POST with confirm.
  - note: verified: live table + filters + detail sheet + send test + packets.csv in radio.js/radio.html; devices sub-tab present. No screenshots (no browser in .venv).
- [x] **T14** P3-D Hardware tab: pins, buzzer/LED pulses, ultrasonic chart + burst test, vibration chart + tap test + buzzer-vibration test, radios, sim inputs, test report
  - check: Test: pins table from /api/system/, pulse buttons refuse during an active alert, burst and tap test results, tests.json download.
  - note: verified: pins, pulse buttons, ultrasonic burst test, vibration histogram + tap test, buzzer-vibration test, sim inputs sub-tab, test report sub-tab. No screenshots.
- [x] **T15** P3-E Logs tab: live viewer, level/logger/text filters, pause + auto-scroll, DEBUG toggle, copy visible, logs.txt and logs.jsonl
  - check: Test: log rows from /api/logs/ with filters, DEBUG toggle calls the D1 endpoint, downloads work.
  - note: verified: live viewer, level/logger/text filters, pause + auto-scroll, DEBUG toggle, copy visible, logs.txt and logs.jsonl links in logs.html/logs.js
- [x] **T16** P3-F System tab: mode card with per-subsystem result, system info, export center, access/token notice, reset counters
  - check: Test: system page renders with MCD_SIMULATE=1, env table shows redacted values, export buttons hit the D7 routes, token form appears when required.
  - note: verified: mode card with per-subsystem result, system info, export center (bundle.zip/sensors.csv/tests.json), token notice, reset counters — checked in system_page.html/system.js and the live /api/system/ response
- [x] **T17** P3-G Acceptance: full suite green, frontend under 120 KB, screenshots or a clear statement that none were taken
  - check: Run the full suite; measure frontend size; screenshots at 800x480, 390x844, 1280x800 if a headless browser is installed, otherwise state that the layout was not checked visually.
  - note: verified: 466 tests green, frontend 68 KB (<120 KB). NOT verified visually: no headless browser in .venv, so no screenshots — stated plainly.
- [x] **T18** P3-H Demo backend (gap found): a runtime job with five scripted steps + start/stop/status endpoints for the Dashboard drawer
  - check: New tests in tests/test_jobs.py: the demo job runs its five steps, an alert aborts it, outputs go off at the end; endpoints answer start/stop/status. Full suite green.
  - note: verified: demo endpoints in web/api.py + views + urls, tests/test_demo_api.py 4 green; full suite 464 OK
- [x] **T19** Sparkline reads as empty when there is no target (flat top line)
  - check: DOM check at 1280x800: polyline has >=6 points with y varying when the sim reports a target; screenshot shows a visible line inside the box.
    - evidence: commit `0739258`

## G3 · D7 export endpoints — done
*Done when:* GET /api/export/{logs.jsonl,packets.csv,sensors.csv,tests.json,bundle.zip} answer with real rows; a test asserts no KEY/SECRET/TOKEN/PASSWORD value appears in any export; full suite green.

- [x] **T20** Verify bundle.zip contents from a live response _(needs T8)_
  - check: Open a real bundle.zip response with Python zipfile and list its entries; assert each entry has rows.
    - evidence: test `live Client().get('/api/export/bundle.zip/') opened with zipfile: 5 entries, 3 lines each after recording event/packet/s`

## G4 · UI audit clean + commit — done
*Done when:* Audit at 1280x800, 800x480 and 390x844 reports no element outside its card and no horizontal scroll; full suite green after the edits; commit made.

- [x] **T21** Measure UI at three sizes, fix overflow/typography, commit
  - check: Audit at three sizes reports 0 problems; full suite green after the edits; commits exist.
    - evidence: commit `35c9490`

## Log
- 2026-12-03 14:22 8 report written
- 2026-12-03 14:22 goal G3 added: D7 export endpoints
- 2026-12-03 14:23 8 report written
- 2026-12-03 14:23 task T20 added: Verify bundle.zip contents from a live response
- 2026-12-03 14:23 20 report written
- 2026-12-03 14:23 T20 evidence: test live Client().get('/api/export/bundle.zi
- 2026-12-03 14:23 20 -> done
- 2026-12-03 14:24 9 report written
- 2026-12-03 14:25 goal G3 done
- 2026-12-03 14:25 goal G2 done
- 2026-12-03 15:47 goal G4 added: UI audit clean + commit
- 2026-12-03 15:49 task T21 added: Measure UI at three sizes, fix overflow/typography, commit
- 2026-12-03 15:50 T21 evidence: commit 35c9490
- 2026-12-03 15:50 21 -> done
- 2026-12-03 15:50 goal G4 done
