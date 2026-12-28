# AVS hardware inventory · 28 December 2026

The Raspberry Pi host exposed two USB serial devices. The [USB transcript](evidence/phase1/usb.txt) records both full by-id paths, session times, modem responses and host-only bridge IDs. [Runtime evidence](evidence/phase1/runtime.txt) shows both leases held concurrently and a clean stop. The sandbox hid USB, so these checks ran directly on the host.

| Evidence | Node A | Node B |
| --- | --- | --- |
| Host USB identification | 2886:0059 Seeed XIAO S3 | 10c4:ea60 CP210x bridge |
| Alias at inspection | /dev/ttyACM0 | /dev/ttyUSB0 |
| Device-reported board | SEEED_XIAO_S3 | HELTEC_WIRELESS_PAPER |
| Firmware | 2.6.11.60ec05e | 2.6.11.60ec05e |
| ID and short name | !62f9fd48 / fd48 | !43591484 / 1484 |
| Device long name | Meshtastic Xiao 868 | Meshtastic 1484 |
| Region and preset | EU_868 / LONG_FAST | EU_868 / LONG_FAST |
| Primary channel 0 | Empty name | Custom name withheld |
| Cached other node IDs, count only | 4 | 3 |
| Physical RF variant | UNKNOWN | UNKNOWN |
| Application session | Registry link ready | Modem ready |

The device response confirms the user's tentative Wireless Paper identification. No Heltec V3 or XBee appeared. The suspected 433/868 MHz split remains unverified. Neither a user-editable name nor a region setting establishes a physical variant. Check the actual radio module labels or purchase records for both boards before RF work. Cached peers do not establish current reachability.

**RF blocked.** The configuration comparison returned INCOMPATIBLE because primary names differed. Keys were neither printed nor compared. No application transmission, peer receipt, latency, RSSI or SNR measurement took place. No flashing or configuration writes occurred. The XIAO USB device number changed between enumerations. Use the by-id identity.

Both device files were root:dialout. No owner was visible to fuser around the sessions. The proximity service unit was absent. Sessions are closed. GPIO was explicitly disabled, with the teammate's sensors and outputs unavailable. Wiring, GPIO mapping on this Pi, measurements, boot behavior and service shutdown remain unverified. Zigbee serial and peer communication remain unverified.

## Phase 3A

[Simultaneous USB inspection](evidence/phase3a/inventory.md) confirmed both node IDs and firmware. Primary names and configured PSK bytes differ. Physical bands, antennas and peer delivery remain unverified. GPIO was disabled.
