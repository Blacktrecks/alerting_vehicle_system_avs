# Plan

## G1 · Implement Prompt 1 (L1-L5) on branch fix/prompt1-app-logic, one commit per item — done
*Done when:* All five Prompt 1 items implemented, each with its own commit; full test suite green (MCD_SIMULATE=1 DJANGO_DEBUG=1 python manage.py test).

- [x] **T1** L1 no-target vs fault
  - check: rte.test green + new tests fail-before/pass-after
  - note: stuck after three tries: you repeated the same action (run: grep -n 'PRX_INVALID_HOLD_MS' tests/test_app.py app/node.py web/api.py; sed -n '10,25p' tests/test_app.py; echo '=== ultrasonic 148-162 ===') three times. Hypotheses tried; needs a different idea or the owner.
    - evidence: commit `8c2f446`
- [x] **T2** L2 remote alerts
  - check: tests/test_app.py passes with new ALR tests
    - evidence: commit `f4f8d36`
- [x] **T3** L3 node names
  - check: name mapping test passes
    - evidence: commit `8848fae`
- [x] **T4** L4 approach trend
  - check: pure-function tests pass, level/buzzer/LED unchanged
  - note: stuck after three tries: the same error came back three times. Hypotheses tried; needs a different idea or the owner.
    - evidence: commit `c72c9e5`
- [x] **T5** L5 api/state fields
  - check: manage.py test fully green, tests per new field
    - evidence: commit `0ee5ac0`

## G2 · Prompt 2: diagnostics backend (D1-D8), one commit per item — active
*Done when:* Branch fix/prompt2-diagnostics contains the prompt-1 commits and D1-D8 implemented, one commit per item, full test suite green.

- [x] **T6** Create the prompt-2 branch carrying the current changes
  - check: git branch --show-current = fix/prompt2-diagnostics and git log shows 8c2f446..0ee5ac0
    - evidence: commit `0ee5ac0`
- [x] **T7** D1 log buffer + rotating file + runtime logging
  - check: tests for the handler, the bounded deque and the rotating file
    - evidence: commit `693698c`
- [x] **T8** D2 packet log ring (last 500, TX/RX, results) _(needs T6)_
  - check: test asserts ring entries with id, time, radio, direction, source/dest, portnum, size, raw hex, decoded fields, result; text messages recorded
  - note: verified: commit ce7292e; tests/test_packets.py PacketRingTests (6 tests) green, full suite 399 tests OK (11 skipped).
    - evidence: commit `ce7292e`
- [x] **T9** D3 sensor history, vibration buckets, step time, pin snapshot _(needs T6)_
  - check: test asserts bounded 10 min history, vibration buckets, slow-step counter, pin snapshot
  - note: verified: commit be5b4b8, full suite 401 tests OK (11 skipped).
    - evidence: commit `be5b4b8`
- [x] **T10** D4 runtime mode switch (Sim/HW/Auto) + /api/mode/ _(needs T6)_
  - check: test: switch refuses while an alert is active, per-subsystem result, no silent fallback in hardware mode
  - note: commit f804533; verified: full suite green 412 tests / 11 skipped, tests/test_mode.py 11 tests OK
    - evidence: commit `f804533`
- [ ] **T11** D5 hardware test jobs in the runtime thread _(needs T6, T9)_
  - check: test: job queue runs one job at a time, alert aborts it, outputs off after each job; refused in simulation where it only makes sense there
- [ ] **T12** D6 system info endpoint with redaction _(needs T6, T9)_
  - check: test: /api/system/ output contains no key value (known values, search the bytes)
- [ ] **T13** D7 query + export endpoints (txt, jsonl, csv, zip) _(needs T7, T8, T9)_
  - check: tests for each query endpoint and each export format; no HMAC/secret key in any export
- [ ] **T14** D8 DASHBOARD_TOKEN access control _(needs T13)_
  - check: test: POST and exports require DASHBOARD_TOKEN when set, behaviour unchanged when not set
- [ ] **T15** D9 docs: architecture.md + testing.md (endpoints, mode switch) _(needs T13, T14)_
  - check: docs/architecture.md and docs/testing.md sections written; full suite green at the end

## Log
- 2026-11-24 14:45 8 report written
- 2026-11-24 14:46 6 -> done
- 2026-11-24 14:46 T7 evidence: commit 693698c
- 2026-11-24 14:46 7 -> done
- 2026-11-24 14:46 T8 evidence: commit ce7292e
- 2026-11-24 14:46 8 -> done: verified: commit ce7292e; tests/test_packets.py PacketRingTe
- 2026-11-24 15:18 9 report written
- 2026-11-24 15:18 T9 evidence: commit be5b4b8
- 2026-11-24 15:18 9 -> done: verified: commit be5b4b8, full suite 401 tests OK (11 skippe
- 2026-11-24 15:18 10 -> doing
- 2026-11-24 15:26 10 -> blocked: stuck after three tries: you repeated the same action (run: 
- 2026-11-24 15:41 10 -> doing: Design settled from the layer test (app may import only rte/
- 2026-11-24 17:01 10 report written
- 2026-11-24 17:01 T10 evidence: commit f804533
- 2026-11-24 17:01 10 -> done: commit f804533; verified: full suite green 412 tests / 11 sk
