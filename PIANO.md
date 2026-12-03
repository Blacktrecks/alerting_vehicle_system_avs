# Plan

## G1 · Prompt 2 diagnostics backend (D1-D8) — active
*Done when:* Branch fix/prompt2-diagnostics has D1-D8 implemented, one commit per item, full suite green

- [ ] **T1** D6: component test history, last 20 per node, in memory, with stale flag
  - check: test asserts a stale entry is marked and the API reports it; no new DB table
- [x] **T2** D5: hardware test jobs run by the runtime thread
  - check: hardware jobs refused in simulation; tests green; committed
  - note: verified: 13 tests in tests/test_jobs.py green, full suite 425 OK (4 skipped), commit f1ffdee. Not verified on real hardware — everything ran in simulation.
- [ ] **T3** D7: test history stale flag when a component is replaced _(needs T1)_
  - check: test asserts a stale entry is marked and the API reports it; no new DB table
- [ ] **T4** D8: silence detection (no log lines, no packets, no test result) _(needs T1)_
  - check: test asserts a run with no log lines and no ring entries is flagged WARN in /api/diagnostics/
- [ ] **T5** D9: diagnostics export keys + read-only dashboard panel _(needs T1, T2)_
  - check: test asserts the export has the 7 keys and the dashboard shows the diagnostics panel (read-only, no DB write)
- [~] **T6** Review the D5 diff against the prompt rules
  - check: review_diff on the D5 change: generator cannot block, no new DB table, additive API keys only

## Log
- 2026-12-03 10:53 goal G1 added: Prompt 2 diagnostics backend (D1-D8)
- 2026-12-03 10:54 task T1 added: D6: component test history, last 20 per node, in memory, wit
- 2026-12-03 10:54 task T2 added: D5: hardware test jobs run by the runtime thread
- 2026-12-03 10:54 task T3 added: D7: test history stale flag when a component is replaced
- 2026-12-03 10:54 task T4 added: D8: silence detection (no log lines, no packets, no test res
- 2026-12-03 10:54 task T5 added: D9: diagnostics export keys + read-only dashboard panel
- 2026-12-03 10:54 2 -> done: verified: 13 tests in tests/test_jobs.py green, full suite 4
- 2026-12-03 10:54 task T6 added: Review the D5 diff against the prompt rules
- 2026-12-03 10:54 6 -> doing
