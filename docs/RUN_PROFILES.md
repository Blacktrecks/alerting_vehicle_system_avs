# Execution profiles

Use Bash in the checkout. Run one foreground worker at a time. Only A is cleared for this demonstration. B–F are later operator procedures. These combinations were checked against [mode selection](../mcd/config.py), [IOC](../ioc/__init__.py), [RTE startup](../rte/__init__.py) and the [registry](../sdc/registry.py). Simulation of one subsystem does not isolate the others.

## A · Fully SIMULATED AND VERIFIED

No peripherals required. From a clean shell run

```bash
MCD_SIMULATE=1 MCD_HW_TESTS=0 MCD_GPIO_ENABLED=0 MCD_RADIO_SIMULATE=1 AVS_IMPACT_MIN_EDGES=3 NODE_AUTOSTART=1 DJANGO_DEBUG=1 .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
```

Check Running, SIMULATED, VALID 300 cm and two SIMULATED LINK indicators. Run [Reset scenario and Start demo](DEMO_SCRIPT.md), simulated loopback or [automated checks](INSTALLATION_GUIDE.md#automated-checks) after stopping. Leave mode unchanged. No external devices, physical tests or pair tool.

## Common preparation for B–F

Use a fresh session per profile after [installation](INSTALLATION_GUIDE.md) and authorization for the connected equipment. Stop any existing owner. Use only reviewed .env values and collected static assets. Disconnect unrelated serial adapters because blank ports allow discovery. A powered board may send autonomous firmware traffic. Keep boards unpowered until antenna, band and operating permission are established or use an approved isolated bench.

```bash
source .venv/bin/activate
set -a
source ./.env
set +a
export MCD_HW_TESTS=0 NODE_AUTOSTART=1 AVS_IMPACT_MIN_EDGES=3
export MCD_VIB2=0
unset ZIGBEE_PORT MCD_ZIGBEE_PORT MESHTASTIC_PORT MCD_MESHTASTIC_PORT MCD_SERIAL_BY_ID_DIR
run_avs_local() {
    python manage.py runserver 127.0.0.1:8000 --noreload
}
```

Enable `export MCD_VIB2=1` only for a verified second input in C or F. For USB profiles first define A and B using the [identity checks](RADIO_CONFIGURATION_GUIDE.md#identify-the-boards). For every profile inspect `/api/state/`, `/api/system/` and `/api/devices/`. Verify output_source and each link's simulated, owned, connected and usb_present fields separately. No B–F profile authorizes a transmission. Avoid the demo, reset, physical message tests and runtime mode switches.

## B · USB with SIMULATED GPIO

Connect B, optionally A as a second independent board. No GPIO required.

```bash
MCD_SIMULATE=0 MCD_GPIO_ENABLED=sim MCD_RADIO_SIMULATE=0 MESHTASTIC_PORT="${B:?identify B}" run_avs_local
```

Expect SIMULATED outputs and samples with a physical modem. Inspect USB CONNECTED and PROTOCOL READY. For A follow the registry step in E. Zigbee stays unavailable with no adapter. Test only local status and handshake. A synthetic reading cannot validate a physical warning.

## C · Physical GPIO with SIMULATED links

After [electrical and Pi sign-off](BREADBOARD_ACCEPTANCE_CHECKLIST.md), connect the checked sensor and output assembly. Leave radios disconnected.

```bash
MCD_SIMULATE=0 MCD_GPIO_ENABLED=1 MCD_RADIO_SIMULATE=1 run_avs_local
```

Expect real sensor mode, GPIO output source and two SIMULATED LINK labels. Live inputs can activate outputs immediately. Perform supervised [individual checks](HARDWARE_INTEGRATION.md#component-checks). Do not use the pair tool or treat simulated packets as reception.

## D · One physical LoRa Meshtastic node

Only one board, no GPIO. Select B or substitute A's by-id path in the assignment.

```bash
MCD_SIMULATE=0 MCD_GPIO_ENABLED=0 MCD_RADIO_SIMULATE=0 MESHTASTIC_PORT="${B:?identify B}" run_avs_local
```

Expect DISABLED sensors and outputs, no distance and one local protocol session. Inspect model and identity in Radio Lab. No pulses, registry connection to the same port or peer test.

## E · Two physical LoRa Meshtastic nodes

Connect A and B. Use B as modem and leave GPIO disabled.

```bash
test -c "${A:?identify A}" && test -c "${B:?identify B}" && ! test "$A" -ef "$B" &&
MCD_SIMULATE=0 MCD_GPIO_ENABLED=0 MCD_RADIO_SIMULATE=0 MESHTASTIC_PORT="$B" run_avs_local
```

Open `/devices/`, Scan USB, verify A's identity and Connect A. Expect D's disabled state and two distinct ready sessions. Check the registry entry separately. No physical send. Close both sessions before a separately approved [pair inspection](RADIO_CONFIGURATION_GUIDE.md).

## F · Fully physical integration · PLANNED

Blocked until the complete [checklist](BREADBOARD_ACCEPTANCE_CHECKLIST.md) passes. Connect accepted GPIO, B, A and the identified XBee adapter for both transports. Without XBee omit its assignment and expect Zigbee offline. Set X to the confirmed adapter path.

```bash
MCD_SIMULATE=0 MCD_GPIO_ENABLED=1 MCD_RADIO_SIMULATE=0 MESHTASTIC_PORT="${B:?identify B}" ZIGBEE_PORT="${X:?identify XBee}" run_avs_local
```

Attach A as in E. Require fresh VALID samples, GPIO, USB protocol readiness and independent serial evidence for XBee. Repeat supervised output and stop checks. Physical application sends remain blocked by design. End-to-end physical alert delivery is unavailable through this startup command.

## Stop and recovery for every profile

Disconnect registry sessions first where applicable. Press Ctrl+C, wait for exit and verify outputs physically off. If unsafe, isolate power immediately. A browser close does not stop the worker. Check `systemctl is-active proximity` and `fuser -v 8000/tcp`. Resolve any remaining owner before restarting. With power isolated disconnect hardware, open a fresh shell and run A. Confirm both virtual links and SIMULATED outputs. For persistent service configuration review .env separately before any restart. See [fault isolation](TROUBLESHOOTING.md).

## Phase 3A

Run one command at a time from the repository root in a fresh shell. Stop the previous server with Ctrl+C. Use the existing private environment for dashboard authentication and signing. Bind only to loopback. Keep physical GPIO off.

Fully simulated

```bash
MCD_SIMULATE=1 MCD_RADIO_SIMULATE=1 MCD_GPIO_ENABLED=0 MCD_HW_TESTS=0 DJANGO_DEBUG=1 NODE_AUTOSTART=1 .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
```

Two USB nodes, read-only inspection on an authorized bench, subject to the [power-up precautions](RADIO_CONFIGURATION_GUIDE.md)

```bash
A=/dev/serial/by-id/usb-Espressif_Systems_seeed-xiao-s3_B8F862F9FD48-if00
B=/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0
test -c "$A" && test -c "$B" && ! test "$A" -ef "$B" &&
MCD_SIMULATE=0 MCD_RADIO_SIMULATE=0 MCD_GPIO_ENABLED=0 MCD_HW_TESTS=0 MESHTASTIC_PORT="$B" DJANGO_DEBUG=1 NODE_AUTOSTART=1 .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
```

Use Devices → Scan USB → Connect on XIAO only. Check both identities at /radio/. For manual RF readiness inspection use this same two-node command. There is no transmit-enabled web launch mode. Leave CLI transmissions suspended pending the [Romanian and hardware checks](RADIO_CONFIGURATION_GUIDE.md#phase-3a--romania).
