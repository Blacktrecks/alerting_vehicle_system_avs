# Troubleshooting AVS

Start at the first failing check. Use the repository root and the [installation environment](INSTALLATION_GUIDE.md). Never use a hardware mode switch to troubleshoot the demo. Isolate power before inspecting wiring. Resume physical checks only under the [acceptance checklist](BREADBOARD_ACCEPTANCE_CHECKLIST.md).

| Symptom | Check and expected result | Recovery |
| --- | --- | --- |
| Application exits | `.venv/bin/python -V` shows 3.11+. `MCD_SIMULATE=1 DJANGO_DEBUG=1 python manage.py check` reports zero issues in the active venv | Check the first traceback. Load reviewed .env for non-debug startup. Replace placeholders, check threshold 1–65535 and run from the checkout |
| Missing dependency | `python -c 'import django, serial, meshtastic, whitenoise'` exits silently. On Pi also check `python -c 'import lgpio'` | Activate .venv, repeat the requirements installation. Ensure system-site-packages and apt lgpio on Pi |
| Service already running | `systemctl is-active proximity` and `fuser -v 8000/tcp` identify the active owner | Use the existing instance or stop the approved unit with `sudo systemctl stop proximity`. Wait for release. No second worker |
| Page fails to load | `curl -I http://127.0.0.1:8000/` should return HTTP 200. `curl -I http://127.0.0.1:8000/static/web/css/app.css` should also succeed | Check tunnel, port and allowed host for 400. Repeat collectstatic for missing styles. For 403 on actions check Settings → Access and refresh CSRF |
| CONNECTION LOST | `curl -fsS http://127.0.0.1:8000/api/state/` returns JSON once polling is possible | Restore server or tunnel. Treat old values as unknown. Wait for fresh samples |
| RUNTIME STOPPED | State is reachable but running is false. `journalctl -u proximity -n 40 --no-pager` shows service errors when installed | Check NODE_AUTOSTART, ownership and step errors. Confirm outputs off, stop the owner and restart profile A |
| Serial permission denied | `id -Gn` includes dialout. `ls -lL "$B"` shows an accessible device after [identification](RADIO_CONFIGURATION_GUIDE.md) | Re-login after group changes. Confirm the adapter path and permissions. Avoid running Django as root |
| Port busy | `fuser -v "$B"` normally shows no PID before startup | Close serial monitors, previous diagnostic or registry owner. Wait for close. Leave lock files alone |
| Meshtastic disconnected | `ls -l /dev/serial/by-id/` and `readlink -e "$B"` resolve the selected device | Check USB data cable, hub power and board identity. Re-scan after reconnect. Check protocol readiness after bounded retries |
| Incompatible radio | Compare region, preset, slot, primary and other enabled channels using the [comparison procedure](RADIO_CONFIGURATION_GUIDE.md) | Keep RF blocked for UNKNOWN or INCOMPATIBLE. Record discrepancies privately. No automatic reconfiguration |
| GPIO chip mismatch | `gpiodetect` should list pinctrl-rp1 on Pi 5. Compare `python -c 'from mcd import pcs; print(pcs._resolve_gpiochip())'` | Clear stale overrides, verify gpio group and set MCD_GPIOCHIP only to the confirmed number |
| No echo | `/api/state/` reports NO_TARGET or FAULT. Inspect target position, common reference, TRIG and protected ECHO | Check the level interface with Pi input disconnected. Stop on unsafe voltage. Retry with a flat target at 50 cm only after sign-off |
| Distance invalid or stale | Require VALID and sample_age_ms below 500. Check `/api/sensors/history/` and worker timing | Resolve DISABLED mode, wiring or delayed steps. Null or raw 65535 is unavailable. Recheck at 50 and 100 cm |
| Buzzer or LED silent | Compare output_source, alert_pattern and commanded levels during a permitted pulse | Check pulse rejection or preemption. Verify LED polarity and resistor, driver orientation, supply and off bias. Never bypass driver |
| Vibration missing | Watch vibration_edges_total while tapping one fitted module. Expect an increase | Check VIB2 selection, 3.3 V output, rising transitions and sensitivity. Check the 300 ms threshold window and 3 s lockout |

To return to simulation, follow [stop and recovery](RUN_PROFILES.md#stop-and-recovery-for-every-profile). Leave the service stopped and verify SIMULATED on both links before demonstrating.
