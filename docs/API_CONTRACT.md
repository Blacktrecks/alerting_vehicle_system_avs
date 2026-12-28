# Phase 1 dashboard contract

Use JSON POST bodies with the Django CSRF header. When DASHBOARD_TOKEN is configured, send X-Dashboard-Token on POST /api/access/token/. Success sets an HttpOnly session cookie for subsequent requests and exports. Invalid credentials return 401. Use HTTPS for network access. The System page clears the input after submission. Existing protected routes also accept the header. Mode reads use the public system snapshot for the selection indicator.

| Endpoint | Contract |
| --- | --- |
| GET /api/state/ | Existing keys retained. Check running, sensor_fault, no_target and distance_cm before interpreting level zero. Mesh and Zigbee connected describe local links. For an alert, use its radio to select the corresponding simulated flag. |
| GET /api/system/ | mode includes mode, source and subsystems. Each subsystem has the legacy state and a display status. GPIO availability describes the host. Pin levels are cached by signal_name. |
| GET and POST /api/mode/ | Send mode sim, hw or auto with confirm true. The raw environment value may also be 1 or 0 on read. Refusal returns 409. Invalid requests leave the worker intact. Initialization errors report rolled_back. |
| GET /api/devices/ | radios, vehicles, devices and log. Inspect link.owned, usb_present, connected, simulated, device, last_contact and error where available. Firmware and names come from device data. node_id at the link root is the AVS identity. Cached peers do not prove receipt. |
| POST /api/devices/scan/, add/, {id}/{action}/ | Scan lists host candidates. Add takes host and port. Actions are connect, disconnect, test and remove. Confirm disconnect and remove. A successful connect request may still be pending. Poll device state. Physical message tests use the separate pair diagnostic. |
| POST /api/mesh/test/ | Optional text, up to 200 encoded bytes. SIMULATED local send only. Real RF is blocked. |
| GET /api/packets/ and /api/logs/ | rows carry packet source, dest, raw_hex and provenance or event fields. The modem filter is modem and directions are rx and tx. Unsupported debug and reset controls were removed. |
| GET /api/sensors/history/ | seconds and limit bound rows. The vibration array contains independent one-second edge buckets. |
| POST /api/sim/distance/, vibration/, remote-alert/ | distance_cm, count, or vehicle plus script and optional radio. V2 and V3 scripts are clear, caution, warning, danger and impact. delivered describes simulated queue insertion. |
| GET /api/sim/demo/status/ and POST start/ or stop/ under the same prefix | Five simulated steps. Start may return 202. Stopping removes the generator. |
| POST /api/pulse/{output}/ and /api/outputs/off/ | duration_ms is 1–2000. Pulse requests can be refused during alerts. Outputs may be reasserted by a warning. POST /api/distance/read/ reads the latest sample. |
| GET /api/tests/ and POST /api/tests/run/ | Send name. Component results are immediate. For jobs, 202 means queued. Poll results by name. A refused or completed job may respond immediately. The all action runs the component list once. |
| GET /api/export/{kind}/ | logs.txt, logs.jsonl, packets.csv, sensors.csv, tests.json and bundle.zip use trailing slashes. tests.json includes runtime job results. |

Use outcome when present and status otherwise. Legacy component status PASS can mean a software assertion passed. SIMULATED identifies simulated success. SKIPPED and BLOCKED describe unavailable prerequisites. An absent result means NOT RUN. No dashboard component PASS alone proves physical actuation or RF receipt. A stopped runtime displays RUNTIME STOPPED, an unavailable sample displays NO DATA unless a higher priority warning applies, and loss of polling displays CONNECTION LOST.

The five tabs remain. /devices/ loads the registry page. /simulation/ and /tests/ select the corresponding Hardware subtab. No Phase 2 redesign is included.
