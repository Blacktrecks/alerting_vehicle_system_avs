# Plan

## G1 · Implement Prompt 1 (L1-L5) on branch fix/prompt1-app-logic, one commit per item — active
*Done when:* All five Prompt 1 items implemented, each with its own commit; full test suite green (MCD_SIMULATE=1 DJANGO_DEBUG=1 python manage.py test).

- [x] **T1** L1 no-target vs fault
  - check: rte.test green + new tests fail-before/pass-after
  - note: stuck after three tries: you repeated the same action (run: grep -n 'PRX_INVALID_HOLD_MS' tests/test_app.py app/node.py web/api.py; sed -n '10,25p' tests/test_app.py; echo '=== ultrasonic 148-162 ===') three times. Hypotheses tried; needs a different idea or the owner.
    - evidence: commit `8c2f446`
- [~] **T2** L2 remote alerts
  - check: tests/test_app.py passes with new ALR tests
- [ ] **T3** L3 node names
  - check: name mapping test passes
- [ ] **T4** L4 approach trend
  - check: pure-function tests pass, level/buzzer/LED unchanged
- [ ] **T5** L5 api/state fields
  - check: manage.py test fully green, tests per new field

## Log
- 2026-11-24 11:39 goal G1 added: Implement Prompt 1 (L1-L5) on branch fix/prompt1-app-logic, 
- 2026-11-24 11:39 task T1 added: L1 no-target vs fault
- 2026-11-24 11:39 task T2 added: L2 remote alerts
- 2026-11-24 11:39 task T3 added: L3 node names
- 2026-11-24 11:39 task T4 added: L4 approach trend
- 2026-11-24 11:39 task T5 added: L5 api/state fields
- 2026-11-24 11:51 1 -> doing
- 2026-11-24 11:59 1 -> blocked: stuck after three tries: you repeated the same action (run: 
- 2026-11-24 12:11 1 -> doing: Blocker was re-reading loops, not a real obstacle; design co
- 2026-11-24 12:22 1 -> blocked: stuck after three tries: you repeated the same action (run: 
- 2026-11-24 13:07 1 report written
- 2026-11-24 13:08 T1 evidence: commit 8c2f446
- 2026-11-24 13:08 1 -> done
- 2026-11-24 13:08 2 -> doing
