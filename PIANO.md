# Plan

## G1 · Implement Prompt 1 (L1-L5) on branch fix/prompt1-app-logic, one commit per item — active
*Done when:* All five Prompt 1 items implemented, each with its own commit; full test suite green (MCD_SIMULATE=1 DJANGO_DEBUG=1 python manage.py test).

- [~] **T1** L1 no-target vs fault
  - check: rte.test green + new tests fail-before/pass-after
  - note: Blocker was re-reading loops, not a real obstacle; design complete, writing now
- [ ] **T2** L2 remote alerts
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
