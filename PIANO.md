# Plan

## G1 · Prompt 2 diagnostics backend (D1-D8) — active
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
- [~] **T7** D6: GET /api/system/ (versions, gpiochip, serial by-id, pins, step stats, redacted env)
  - check: test asserts /api/system/ reports versions, gpiochip label, serial by-id classification, pin table with live level, thread alive, steps and avg/max step time, mode, and that KEY/SECRET/TOKEN/PASSWORD 
- [ ] **T8** D7: read-only query endpoints + exports (logs.txt/jsonl, packets.csv, sensors.csv, tests.json, bundle.zip)
  - check: test asserts each query endpoint and each export works, and that no export contains the HMAC key or the Django secret key (known values, searched as bytes)
- [ ] **T9** D8: optional DASHBOARD_TOKEN for POST and exports
  - check: test asserts POST and export require DASHBOARD_TOKEN when set (constant-time compare, cookie), and behave as today when it is not; .env.example updated
- [ ] **T10** Document D1-D8 in docs/architecture.md and docs/testing.md
  - check: docs/architecture.md and docs/testing.md list the new endpoints and the mode switch; full suite green; committed per item

## Log
- 2026-12-03 10:54 2 -> done: verified: 13 tests in tests/test_jobs.py green, full suite 4
- 2026-12-03 10:54 task T6 added: Review the D5 diff against the prompt rules
- 2026-12-03 10:54 6 -> doing
- 2026-12-03 11:34 6 report written
- 2026-12-03 11:35 6 -> done: verified: see the report; commit 28fffea
- 2026-12-03 11:35 1 -> doing
- 2026-12-03 11:36 T1 dropped: The prompt has no test-history item: Prompt 2 is D1-D8 (D6 =
- 2026-12-03 11:36 T3 dropped: Renumbered: D7 is the query and export endpoints, not a stal
- 2026-12-03 11:36 task T7 added: D6: GET /api/system/ (versions, gpiochip, serial by-id, pins
- 2026-12-03 11:36 task T8 added: D7: read-only query endpoints + exports (logs.txt/jsonl, pac
- 2026-12-03 11:36 task T9 added: D8: optional DASHBOARD_TOKEN for POST and exports
- 2026-12-03 11:36 task T10 added: Document D1-D8 in docs/architecture.md and docs/testing.md
- 2026-12-03 11:36 T4 dropped: Silence detection is not in Prompt 2; it belongs to the UI p
- 2026-12-03 11:36 T5 dropped: The diagnostics export keys are covered by the real D7 task;
- 2026-12-03 11:36 7 -> doing
