# Phase 3B · LoRa Meshtastic bench procedure

## Standalone text acceptance

On 2026-12-28 the official Meshtastic Python SerialInterface read A (!62f9fd48) and B (!43591484) over separate USB ports. Both reported firmware 2.6.11.60ec05e, EU_868, TX enabled, configured power 27 dBm and MQTT enabled. Neither used AVS_TEST. No writes or test sends were requested. The [inventory](HARDWARE_INVENTORY.md) still lacks the Heltec band option and confirmation of antenna suitability. Powered firmware may transmit autonomously.

For ordinary operation accept applicable manufacturer EU conformity documentation and a supported radio, firmware configuration and antenna used as intended under [RED Article 7](https://eur-lex.europa.eu/eli/dir/2014/53/oj) and the Romanian limits below. A supplied matching antenna is sufficient. No separate laboratory ERP, bandwidth, feed loss or tuning measurements are required for that case. Resolve any incompatible or unidentified variant before transmitting.

1. Stop AVS. Use the official Python library with one SerialInterface per by-id path. Confirm the two IDs and retain private backups. Apply the approved profile below and reconnect to verify both readbacks, comparing keys privately.
2. Keep [EU_868 duty-cycle enforcement](https://meshtastic.org/docs/getting-started/initial-config/) active and respect firmware holdoffs and all traffic limits. No manual airtime ledger is required for normal compliant operation.
3. Subscribe to meshtastic.receive.text before using sendText on channel 0 with a unique message, hopLimit=0 and wantAck=False to the opposite node. Repeat in reverse with different text. For each pass require the other USB interface to receive the matching packet ID, source, destination and text over radio without MQTT. Cached peers and send acknowledgements cannot establish delivery.

The standalone test needs no AVS credentials, signed alert or per-message release. The dashboard controls below apply only to AVS.

## AVS startup

From the repository root in Bash with the existing private environment. Use one profile at a time and stop the foreground process with Ctrl+C. Keep the existing private dashboard token and MESH_HMAC_KEY out of commands and screenshots.

Load the existing signing key for either profile. This checkout uses plain unquoted .env values. The dashboard token is currently empty, which blocks physical sends. For any later authorized RF session first provision a private DASHBOARD_TOKEN and authenticate in Settings → Access. Never put the channel PSK in either variable.

```bash
export MESH_HMAC_KEY="$(sed -n 's/^MESH_HMAC_KEY=//p' .env)"
export DASHBOARD_TOKEN="$(sed -n 's/^DASHBOARD_TOKEN=//p' .env)"
```

Fully SIMULATED

```bash
MCD_SIMULATE=1 MCD_RADIO_SIMULATE=1 MCD_GPIO_ENABLED=0 MCD_HW_TESTS=0 DJANGO_DEBUG=1 NODE_AUTOSTART=1 .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
```

Physical radio-only inspection on the isolated bench

```bash
A=/dev/serial/by-id/usb-Espressif_Systems_seeed-xiao-s3_B8F862F9FD48-if00
B=/dev/serial/by-id/usb-Silicon_Labs_CP2102_USB_to_UART_Bridge_Controller_0001-if00-port0
test -c "$A" && test -c "$B" && ! test "$A" -ef "$B" &&
MCD_SIMULATE=0 MCD_RADIO_SIMULATE=0 MCD_GPIO_ENABLED=0 MCD_HW_TESTS=0 MESHTASTIC_PORT="$B" DJANGO_DEBUG=1 NODE_AUTOSTART=1 .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
```

B is the modem. Open Devices, scan USB and connect A only. Check both IDs in Radio Lab. Driver Mode must show NO DATA. Disconnect A before stopping. With the server stopped and A and B defined above, the independent USB diagnostic is

```bash
MCD_SIMULATE=0 MCD_GPIO_ENABLED=0 MCD_HW_TESTS=0 .venv/bin/python -m sdc.radio_pair "$A" "$B"
```

The host bridge moves identity records in memory. It supplies no radio evidence. Earlier CLI transmit instructions are suspended.

## Approved standalone profile

Both original profiles were read from identity-checked USB sessions. The private directory `~/.local/state/avs/phase3b` is mode 0700. Files are mode 0600. A.cfg and B.cfg preserve the reported owner names, channels, local config and module config. These are configuration backups, not flash images. A-proposal.cfg and B-proposal.cfg contain only the proposed channel, LoRa and MQTT sections. No changes were applied.

| Setting | Both nodes |
|---|---|
| Channel 0 | Sole primary AVS_TEST, shared randomly generated 32-byte PSK stored privately, separate from the AVS signing key |
| Modem | EU_868, use preset enabled, LONG_FAST, channel_num 0 (auto), offset and override frequency zero |
| Isolation | MQTT module disabled, channel uplink and downlink disabled, ignore_mqtt true, config_ok_to_mqtt false |
| Power | 5 dBm on each in place of 27, duty override false, existing TX enable unchanged |
| Other settings | Preserve each node's settings |

Both original profiles and offline proposals were parsed and checked for automatic selection. [Meshtastic radio settings](https://meshtastic.org/docs/overview/radio-settings/) specify one EU 868 slot for this 250 kHz preset. Expected slot 1 centers on 869.525 MHz. This is the nominal center frequency.

## Romania and release conditions

[ANCOM SRD-01](https://www.ancom.ro/wp-content/uploads/2026/01/RO_IR_SRD_01_Dispozitive_radio_de_proximitate_cu_raza_mica_de_actiune_nespecifice_ro_2025.pdf) and [EU Decision 2025/105, band 54](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32025D0105) specify 500 mW ERP in 869.40–869.65 MHz with spectrum access and interference mitigation requirements or a duty cycle of at most 10%. Under that alternative account for all emissions per transmitter over any continuous hour, at most 360 s including autonomous traffic, relays and protocol activity.

## AVS dashboard trials only

With both sessions open, select A or B and the opposite receiver, or use Swap. Select TEXT and enter 1–200 UTF-8 bytes, or CLEAR. Send SIMULATED remains independent. The physical button requires an authenticated dashboard and a local one-use operator release. No release was created.

After all checks and approval, the responsible operator records a private `approved.json` in the same directory with source (A or B), kind (TEXT or CLEAR), issued (Unix seconds), hardware_erp_airtime_approved (true), tx_dbm and observed_hz (each a mapping of A and B to the individually verified numbers). Never fill observations from predictions. The release expires after 60 seconds and is consumed before submission. One pending trial at most. No automatic application retries. Confirm firmware behavior on the isolated bench.

| Trial | Direction | Payload | Actual RF outcome |
|---|---|---|---|
| T1 | A → B | Custom text | BLOCKED |
| T2 | B → A | Custom text | BLOCKED |
| T3 | A → B | Signed AVS CLEAR | BLOCKED |
| T4 | B → A | Signed AVS CLEAR | BLOCKED |

SUBMITTED records a local packet ID. Require an independent receiving USB callback with matching addresses, ID, port and bytes, no MQTT and a valid HMAC for CLEAR. Inspect the row for payload, RSSI, SNR and elapsed host time from submission to callback. Missing metrics stay blank. TIMEOUT after 30 seconds never triggers a resend. RF VERIFIED describes peer delivery only.

## Rollback after an approved change

No rollback is currently needed. Stop AVS, isolate the bench, recheck both IDs against A and B above and restore only the changed node. These commands restore its original channel and LoRa and MQTT sections. Output is suppressed because the CLI can print channel URLs containing secrets. Stop on failure. Restoring the original power and MQTT options requires the same precautions.

```bash
D="$HOME/.local/state/avs/phase3b"
restore_avs_profile() {
    test -c "$1" && test -s "$D/$2-rollback.cfg" &&
    .venv/bin/meshtastic --port "$1" --configure "$D/$2-rollback.cfg" >/dev/null 2>&1
}
restore_avs_profile "$A" A
# Separately, only if B also needs restoration
restore_avs_profile "$B" B
```

Reconnect each node and compare its freshly read channel settings, LoRa and MQTT sections privately against its original backup. The rollback files were parsed offline. No restore was executed.
