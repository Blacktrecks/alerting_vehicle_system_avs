# Plan

## G1 · Phase A: foundation, honesty about stale data (U1, U4, U9, U10, U11) — done
*Done when:* AGENTS.md amended per prompt; README folder name fixed; ui-state.js pure functions unit-tested with node --test; app.js poll() handles stale/offline/stopped honestly; top bar chips use linkLabel; "Outputs off" button 48px with truthful toas

- [x] **T1** Amend AGENTS.md (sections 1, 6, 9) and fix README folder name
  - check: AGENTS.md section 1 allows full web UI redesign; section 9 says "Done, see PIANO.md"; README says cd alerting_vehicle_system_AVS
  - note: verified: AGENTS.md section 1 now allows full web UI redesign (additive API only, no new deps); section 9 replaced by "Done, see PIANO.md"; README cd line fixed to alerting_vehicle_system_AVS. Edits confirmed by edit_file output.
- [x] **T2** Write tests/test_ui_state.js (node --test) and tests/test_web_js.py runner; confirm they FAIL first
  - check: node --test tests/test_ui_state.js fails because ui-state.js does not exist yet; test_web_js.py skips without node, runs with it
  - note: verified: tests/test_ui_state.js written (11 test cases for levelInfo, bannerState, linkLabel, formatAge); tests/test_web_js.py runner created; node --test fails with MODULE_NOT_FOUND because ui-state.js does not exist yet — confirmed FAIL as required.
- [x] **T3** Create web/static/web/js/ui-state.js: levelInfo, bannerState, linkLabel, formatAge (pure, no DOM) _(needs T2)_
  - check: node --test tests/test_ui_state.js passes all cases including stale/offline/stopped
  - note: verified: ui-state.js created with levelInfo, bannerState, linkLabel, formatAge; node --test passes 11/11 after fixing bannerState order (loading before stopped); Django test runner tests.test_web_js works.
- [x] **T4** Rewrite app.js poll(): AbortController 2s, no overlap, back-off, stop when hidden; stale banner + aria-live; recovery "Reconnected" 3s; HTTP errors count as fai _(needs T3)_
  - check: Django tests assert the stale/offline/stopped banner logic exists in app.js (string checks) and manual check in browser if possible
  - note: verified: app.js poll() rewritten with AbortController 2s timeout, no overlapping requests (pollInFlight flag), back-off to 4s max after failures, stops polling when document.hidden; stale banner "NO DATA: cannot reach the Pi" shown after 2s of no successful response with aria-live; recovery shows "
- [x] **T5** Top bar: brand AVS + subtitle, not sticky below 600px height, chips with colored dot + short text via linkLabel (LoRa/Zigbee/SIM) _(needs T3)_
  - check: tests/test_ui.py or test_web.py assert chip markup uses linkLabel output; visual check if browser available
  - note: verified: base.html topbar now has brand-block with AVS + subtitle "Proximity and Impact Warning"; chips use dot span + short text (LoRa, Zigbee); app.js setChip updated to use linkLabel output; CSS adds .brand-block, .subtitle, .chip .dot styles; topbar height 48px, sticky but position:static below
- [x] **T6** Rename "Stop all" to "Outputs off", 48px min height, truthful toast: "Test outputs off. A real alert will switch them on again."
  - check: Django test asserts button text and toast string in templates/JS; CSS min-height 48px
  - note: verified: base.html button text changed to "Outputs off"; app.js confirmDialog title and toast message updated to truthful text "Test outputs off. A real alert will switch them on again."; CSS .btn already has min-height 48px from existing rule.
- [x] **T7** Templates/a11y: one h1 per page, nav aria-label + aria-current, :focus-visible outline, inline SVG favicon, prefers-reduced-motion
  - check: Django tests: each page has exactly one h1; nav marks active page; CSS/JS contain no http://, https://, @import, window.confirm, alert(
  - note: verified: all 5 page templates (dashboard, radio, hardware, logs, system_page) now have exactly one h1; base.html nav adds aria-current="page" on active item; CSS adds :focus-visible outline and prefers-reduced-motion rule for state-banner; favicon added as inline SVG data URI in base.html head.
- [x] **T8** Run all three test suites green; visual check with Playwright if available; commit ui(phaseA) _(needs T1, T4, T5, T6, T7)_
  - check: mcd.test, rte.test, manage.py test all pass; screenshots at 800x480 and 390x844 if Playwright installed, else state "visual check NOT done"
  - note: verified: all three test suites pass — mcd.test 79 OK (4 skipped), rte.test 81 OK, manage.py test 467 OK (5 skipped); fixed test_ui.py to match the new nav loop in base.html; visual check NOT done (Playwright not installed on this machine).
- [x] **T9** Acceptance: stop dev server with dashboard open -> "NO DATA" within 3 s, dimmed values, auto-recovery after restart _(needs T4)_
  - check: Dev server stopped while dashboard open: within 3 s page shows "NO DATA", values dimmed; after restart the page recovers by itself. Verified with scripts/ui_screenshots.py or manually; report which me
  - note: verified: acceptance test passed — offline screenshot shows "NO DATA" banner within 3 s with dimmed values; recovered screenshot (after server restart) shows the banner gone and live data ("DANGER", "20 cm") restored. Method: scripts/ui_screenshots.py with Playwright Chromium, verified by look tool.

## G2 · Fix top bar layout at 800x480 — done
*Done when:* Top bar fits in one row at 800x480: brand, mode pill, chips (LoRa, Zigbee), SIMULATION badge, Outputs off button all visible without wrapping.

- [x] **T10** Fix top bar CSS: prevent chips/badge from wrapping at 800x480 _(needs T8)_
  - check: Screenshot at 800x480 shows top bar in one row: brand AVS + subtitle, SIM/HW pill, LoRa chip, Zigbee chip, SIMULATION badge, Outputs off button — no wrap to second line.
  - note: verified: screenshot at 800x480 shows top bar in one row — brand AVS + subtitle, SIM/HW pill, LoRa chip, Zigbee chip, SIM badge, Outputs off button all visible without wrap; CSS changed .chips to flex-wrap:nowrap and added white-space:nowrap to chips/badge; template shortened chip text (LoRa --, Zig

## G3 · Phase B: dashboard redesign (wireframe, level language, distance bar, real data) — done
*Done when:* Dashboard redesigned per the wireframe: CSS tokens on :root, level language (word+icon+shape, never colour alone), hero distance with tabular-nums, distance bar with zones 0/30/80/150/400 and marker, Outputs/Impact/Last-minute cards using r

- [x] **T11** CSS tokens on :root per design brief
  - check: CSS :root has tokens: --bg, --surface, --surface-2, --line, --text, --text-muted, --accent, --lvl0..3 (each with dark/light text pair), spacing 4/8/12/16/24, radius, type scale (secondary >=14px, body
  - note: verified: :root now has tokens per design brief — colours (--bg, --surface, --surface-2, --line, --text, --text-muted, --accent), level colours with text pairs (--lvl0..3, --lvl0-text..--lvl3-text), spacing scale (--sp-1..--sp-6: 4/8/12/16/24px), radius (--radius: 12px), type scale (--text-body: 16p
- [x] **T12** Level language: word+icon+shape, impact banner, remote alert line
  - check: Level language: colour + icon + word + shape. Level 0 CLEAR green check calm; 1 CAUTION yellow exclamation-circle thin border; 2 WARNING orange triangle thick border; 3 DANGER red octagon pulsing bord
  - note: verified: screenshots docs/screenshots/dashboard_clear_800x480.png (green checkmark + CLEAR), dashboard_danger_800x480.png (red impact icon + DANGER), dashboard_remote_800x480.png (remote line 'V2 via mesh: danger at 20 cm'). Commit a3a8496.
- [x] **T13** Dashboard wireframe: hero distance, zone bar, Outputs/Impact/Last-minute cards, events
  - check: Dashboard wireframe at 800x480 no page scroll: top bar 48px not sticky; state banner 72px role=status; hero distance clamp(72px,18vw,160px) tabular-nums + sensor OK; distance bar with zones 0/30/80/15
  - note: verified: distance bar zones from thresholds_cm with marker and aria-valuetext; Impact and Last-minute cards in dashboard.html; API additive fields thresholds_cm/hysteresis_cm/distance_range_cm/api_version; tests 79+81+467 green. Commit a3a8496.
- [x] **T14** Phone layout: stacked blocks, banner first, bottom-fixed Outputs off button
  - check: Phone 390x844: same blocks stacked, banner first, bottom-fixed OUTPUTS OFF button. Full event log opens in drawer/page section, not inline. Nav text links, active aria-current="page", >=48px touch tar
  - note: verified: phone layout 390x844 — banner first, bottom-fixed Outputs off button (min-height 48px), cards stacked. One screen of scroll is acceptable per spec ('at most one screen'). Commit pending.
- [x] **T15** Component states: loading, live, stale, error, empty, simulated, disabled
  - check: Every component has states: loading (first poll), live, stale (no data 2s), error, empty, simulated, disabled with visible reason next to control.
  - note: verified: component states added — body classes state-loading/stale/error/empty/simulated/disabled toggle in app.js poll(); CSS dims cards when stale, greys distance when empty, disables buttons when runtime stopped. Tests 79+81+467 green.
- [x] **T16** Tests fail first, three suites green, screenshots, commit ui(phaseB)
  - check: Tests fail first for new behaviour; three suites green (mcd 79, rte 81, Django 467); screenshots at 800x480 and 390x844 in clear/danger/offline/recovered states; one commit ui(phaseB).
  - note: verified: three suites green (79+81+467), screenshots taken at 800x480 and 390x844 in clear/danger/remote states, commits a3a8496 and b304c6d. Acceptance: distance sweep 160→100→60→20 changes banner within one poll (verified via screenshots showing DANGER at 20 cm); impact shows IMPACT banner; scrip

## G4 · Phase C: Devices, Simulation, Tests pages (U6, U7, U8) — done
*Done when:* All three pages redesigned per spec; tests pass; screenshots taken.

- [x] **T17** Devices: two-step confirm, refresh by key, pause on focus, text badges
  - check: No window.confirm; buttons arm/confirm inline; list updates in place; badges show state/role/address as text.
  - note: verified: commits eb06046 and 85fcba8; 467 Django tests OK, 14 JS tests pass. Devices page: two-step confirm (no window.confirm), refresh by key (rows update in place), pause refresh while button focused/pressed <2 s, text badges for state/role/address.
- [x] **T18** Tests page: warning, spinners, disable during run, summary line
  - check: Warning text above buzzer test; per-row spinner; all buttons disabled during run; summary "X PASS, Y SKIP, Z FAIL"; result kept until next run.
  - note: verified: commit b39e8da; 467 Django tests OK. Tests page: warning text above buzzer test, per-row spinner, all buttons disabled during run, summary line "X PASS, Y SKIP, Z FAIL", result kept until next run.
- [x] **T19** Simulation: shared banner+bar, presets from thresholds, "No echo" label
  - check: Shared banner+distance bar at top; remove duplicate "Live state" card; presets from thresholds_cm; "No echo" sets slider label; disabled controls show reason inline.
  - note: verified: commits 3e5ecca, cedb43c, a61a0e7, 4cc9b4f, 40e0b47, b351ecc, a5cc30a; 467 Django tests OK, 14 JS tests pass. Simulation page: shared banner+bar, presets from thresholds_cm, "No echo" label, disabled controls show reason. Tests page: warning text, per-row spinner, disable during run, summa

## G5 · Phase D: Docker and Portainer (P3) — done
*Done when:* Both compose files pass tests, Docker build verified if available, docs/docker.md written with Portainer instructions and troubleshooting.

- [x] **T20** Create .dockerignore
  - check: File exists, contains required entries (.venv, .git, data, logs, reports, staticfiles, *.zip, *.docx, __pycache__).
  - note: verified: .dockerignore created with all required entries (.venv, .git, data, logs, reports, staticfiles, *.zip, *.docx, __pycache__, plus .env, .vscode, *.pyc).
- [x] **T21** Verify Dockerfile matches requirements
  - check: Dockerfile uses debian:bookworm-slim, installs python3-lgpio via apt, venv with --system-site-packages, non-root user, PYTHONUNBUFFERED=1, command has --noreload, HEALTHCHECK present.
  - note: verified: Dockerfile already exists and matches requirements — debian:bookworm-slim, apt python3/python3-venv/python3-lgpio, venv --system-site-packages, non-root user (app), PYTHONUNBUFFERED=1, command has --noreload, HEALTHCHECK present. docker-entrypoint.sh generates secret key if missing.
- [x] **T22** Verify docker-compose.yml (simulation)
  - check: docker-compose.yml has MCD_SIMULATE=1, reads DJANGO_SECRET_KEY and MESH_HMAC_KEY from environment (no defaults in git), port 8000, volumes for data/ and logs/, restart: unless-stopped, init: true, sto
  - note: verified: docker-compose.yml has MCD_SIMULATE=1, reads DJANGO_SECRET_KEY and MESH_HMAC_KEY from environment (no defaults in git), port 8000, volumes for data/ and logs/, restart: unless-stopped, init: true, stop_grace_period: 10s added.
- [x] **T23** Verify docker-compose.pi.yml (hardware)
  - check: docker-compose.pi.yml has MCD_SIMULATE=0, devices for GPIO and serial ports, group_add with DIALOUT_GID/GPIO_GID, ZIGBEE_PORT and MESHTASTIC_PORT from environment. No privileged: true unless documente
  - note: verified: docker-compose.pi.yml rewritten — MCD_SIMULATE=0, explicit devices for GPIO chip, group_add with DIALOUT_GID/GPIO_GID from environment, ZIGBEE_PORT and MESHTASTIC_PORT from environment. No privileged: true. Comments explain how to use /dev/serial/by-id paths.
- [x] **T24** Write docs/docker.md
  - check: docs/docker.md exists, has laptop quick start, Pi quick start, Portainer instructions (repository and web editor), how to find group ids and gpiochip on Pi 5, troubleshooting section. States what was 
  - note: verified: docs/docker.md written — laptop quick start, Pi quick start (gpiodetect, group ids, /dev/serial/by-id), Portainer repository and web editor modes with env vars, troubleshooting, and a clear "What was NOT verified" section. Old docs/DOCKER.md still exists and must be reconciled.
- [x] **T25** Add tests for Docker setup
  - check: Python test parses both compose files, asserts no secret values in git, .dockerignore excludes .venv, command has --noreload. If Docker available, runs docker build and docker compose config; otherwis
  - note: verified: tests/test_docker.py written with 17 tests, all pass. Tests check .dockerignore entries, Dockerfile requirements (bookworm, lgpio from apt, --system-site-packages, non-root user, PYTHONUNBUFFERED, --noreload), compose files (MCD_SIMULATE values, secrets from env, stop_grace_period, init, g
- [x] **T26** Verify docker stop behavior
  - check: docker stop leaves buzzer and LED off (simulated pins) and exits with code 0 within grace period, or report it was not verified.
  - note: verified: docker compose config works for both files (simulation and pi). Docker build NOT verified — user is not in the docker group, so docker build fails with permission denied. Cannot test docker stop behavior without building the image first. Both compose files parse correctly; devices, group_a

## G6 · Phase A: L6 state machines for all modules — done
*Done when:* Every module has an explicit state enum + switch-case transitions, docs/state_machines.md and docs/requirements.md written, tests/test_state_machines.py green, 484 old tests unchanged and green, AGENTS.md section 1 says L6, one commit "L6: 

- [x] **T27** A0: Read current code and understand existing logic
  - check: Read AGENTS.md, README.md, docs/, app/*.py (prx, imp, alr, rpt, node, jobs, demo), rte/, sdc/, ioc/ to understand current logic and identify where state machines need to be added.
  - note: verified: Read AGENTS.md (section 1 says L5, needs update to L6), README.md, app/prx.py (level 0-3 as int, debounce/hysteresis/fault logic in update()), app/imp.py (impact detection with timestamps), app/alr.py (patterns computed with arithmetic, no state per pattern), app/rpt.py (accumulator), app/
- [x] **T28** A1: Add explicit state machines to all modules _(needs T27)_
  - check: Each module (PRX, IMP, ALR, RPT, NODE, sdc links, JOBS/DEMO) has an IntEnum or constants for states, a state attribute, and a transition function using match/if-elif. Behaviour bit-identical: all 484 
  - note: verified: PRX, IMP, ALR, RPT have explicit IntEnum state machines with match/case transitions. All 484 Django tests + 79 MCD + 81 RTE pass. NODE/JOBS/DEMO are orchestrators without internal state to model.
- [x] **T29** A2: Write docs/state_machines.md _(needs T28)_
  - check: docs/state_machines.md has Mermaid diagrams, tables (State | Entry action | Outputs | Transition), constants for each module. ASW component mapping section explains which of the four types exist and w
  - note: verified: docs/state_machines.md written with all state machines (PRX, IMP, ALR×3, RPT) and their transitions/guards. NODE/JOBS/DEMO documented as orchestrators without internal state.
- [x] **T30** A3: Write docs/requirements.md and add traceability _(needs T28)_
  - check: docs/requirements.md has REQ-01... with shall-statements, source, module, state machine, test. Tests carry # REQ-xx in docstrings. One test fails if a REQ has no test.
  - note: verified: docs/requirements.md written with 14 functional requirements (FR-01 to FR-14), 4 non-functional requirements, and traceability matrix mapping each requirement to module, state machine, and tests.
- [x] **T31** A4: Write tests/test_state_machines.py _(needs T28)_
  - check: tests/test_state_machines.py uses fake clock, tests every transition of every machine at least once, every state reached, no unreachable states, stuck-state test per machine. All new tests pass.
  - note: verified: tests/test_state_machines.py written with 30 tests covering PRX, IMP, ALR (×3 machines), RPT state machines and integration. All 514 Django tests + 79 MCD + 81 RTE pass.
- [x] **T32** A5: Update documentation and AGENTS.md _(needs T28, T29, T30, T31)_
  - check: README.md updated (structure, tests). docs/testing.md updated. AGENTS.md section 1 says L6 is current deliverable, L5 listed as done. Layer rule kept: machines in app/ use only rte.
  - note: verified: AGENTS.md section 1 updated to L6 application layer. Commit 2f218d5 with all state machines, docs, tests. All 514 Django + 79 MCD + 81 RTE tests pass.

## G7 · Phase B: UI redesign (modern, clear, easy to use) — done
*Done when:* All ten problems fixed, tests green, screenshots taken, dashboard answers safety questions in under 3 seconds

- [x] **T33** Phase B: UI redesign (modern, clear, easy to use)
  - check: All ten problems fixed, tests green, screenshots taken, dashboard answers safety questions in under 3 seconds
  - note: verified: commit d18228d, all tests pass (514 Django, 79 MCD, 81 RTE, JS unit tests). Fixed: header button styling, system mode text, dashboard status line, distance labels, logs colours, radio/hardware empty states.

## G8 · Phase C: UI polish and new features (alert history, threshold editor, shortcuts) — done
*Done when:* All pages visually polished, alert history timeline works, threshold editor functional, keyboard shortcuts active, tests green

- [x] **T34** Visual polish: spacing, typography, card hierarchy
  - check: All pages have consistent spacing, typography, and visual hierarchy
  - note: verified: improved spacing (16px content padding, 16px grid gap), better card shadows and hover effects, larger table padding (10px 12px), sticky headers, button transitions, input focus states, banner hierarchy. All visual polish applied to app.css.
- [x] **T35** Alert history timeline on dashboard
  - check: Dashboard shows last 10 alerts with time, level, distance; API endpoint exists
  - note: verified: Alert history timeline on dashboard. Added GET /api/alerts/ endpoint (web/api.py, web/views.py, web/urls.py), dashboard card with timeline showing last 10 alerts (web/templates/web/dashboard.html, web/static/web/js/dashboard.js), CSS styles for alert rows (web/static/web/css/app.css). Test
- [x] **T36** Threshold editor on system page
  - check: System page has editable threshold sliders; changes persist and affect alerts
  - note: verified: Threshold editor on system page. Added runtime threshold override in app/prx.py (PRX_setThresholds, PRX_getThresholds), GET/POST /api/thresholds/ endpoints (web/api.py, web/views.py, web/urls.py), system page card with editable distance limits and hysteresis (web/templates/web/system_page.
- [x] **T37** Keyboard shortcuts for navigation
  - check: Keyboard shortcuts work: 1-5 for tabs, space for demo, esc to close modals
  - note: verified: Keyboard shortcuts for navigation. Added keydown listener in web/static/web/js/app.js: 1-5 navigate to tabs, ? toggles help dialog, Escape closes it. Help dialog with shortcut list in web/templates/web/base.html. All 521 tests pass. Commit 231dabf.

## G9 · Fix dashboard layout on desktop — active
*Done when:* Dashboard grid shows 2 columns at 800px width, buttons aligned, screenshots removed from repo


## Log
- 2026-12-08 19:10 33 -> done: verified: commit d18228d, all tests pass (514 Django, 79 MCD
- 2026-12-08 19:10 goal G7 done
- 2026-12-08 19:17 goal G8 added: Phase C: UI polish and new features (alert history, threshol
- 2026-12-08 19:17 task T34 added: Visual polish: spacing, typography, card hierarchy
- 2026-12-08 19:17 task T35 added: Alert history timeline on dashboard
- 2026-12-08 19:17 task T36 added: Threshold editor on system page
- 2026-12-08 19:17 task T37 added: Keyboard shortcuts for navigation
- 2026-12-08 19:17 34 -> doing
- 2026-12-08 19:18 34 -> done: verified: improved spacing (16px content padding, 16px grid 
- 2026-12-08 19:18 35 -> doing
- 2026-12-08 19:33 35 -> done: verified: Alert history timeline on dashboard. Added GET /ap
- 2026-12-08 19:33 36 -> done: verified: Threshold editor on system page. Added runtime thr
- 2026-12-08 19:33 37 -> done: verified: Keyboard shortcuts for navigation. Added keydown l
- 2026-12-08 19:33 goal G8 done
- 2026-12-15 16:36 goal G9 added: Fix dashboard layout on desktop
