# Plan

## G1 · Implement Prompt 1 (L1-L5) on branch fix/prompt1-app-logic, one commit per item — active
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
- [!] **T4** L4 approach trend
  - check: pure-function tests pass, level/buzzer/LED unchanged
  - note: stuck after three tries: the same error came back three times. Hypotheses tried; needs a different idea or the owner.
    - evidence: commit `c72c9e5`
- [~] **T5** L5 api/state fields
  - check: manage.py test fully green, tests per new field

## Log
- 2026-11-24 13:08 T1 evidence: commit 8c2f446
- 2026-11-24 13:08 1 -> done
- 2026-11-24 13:08 2 -> doing
- 2026-11-24 13:27 2 report written
- 2026-11-24 13:27 3 -> doing
- 2026-11-24 13:28 T2 evidence: commit f4f8d36
- 2026-11-24 13:38 3 report written
- 2026-11-24 13:38 T3 evidence: commit 8848fae
- 2026-11-24 13:38 3 -> done
- 2026-11-24 13:38 4 -> doing
- 2026-11-24 13:43 4 -> blocked: stuck after three tries: the same error came back three time
- 2026-11-24 13:45 4 report written
- 2026-11-24 13:45 5 -> doing
- 2026-11-24 13:45 2 -> done
- 2026-11-24 13:45 T4 evidence: commit c72c9e5
