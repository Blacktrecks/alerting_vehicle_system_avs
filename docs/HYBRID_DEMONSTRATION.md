# Hybrid demonstration protocol

**Phase 3D physical run pending.** Use the [bench prerequisites](REAL_LORA_TESTING.md) and [launcher](RUN_PROFILES.md). Both boards share one Pi. Firmware may transmit independently of AVS. Only proceed on the approved bench with the responsible operator present.

1. Launch hybrid. In Settings enter the existing private dashboard token. Confirm SIMULATED sensors and outputs. In Radio Lab verify both protocol identities and the AVS_TEST match. Stop on mismatch. Keep Driver Mode open in a second window.
2. Select sender A, monitor B and leave Broadcast selected. All private channel members can receive. Direct remains a separate choice with historical NO_CHANNEL failures.
3. Expand **Hybrid** and apply 60 cm. Wait for a stable SIMULATED WARNING. Enable **Sign current proximity** and select WARNING. Applying distance alone must produce no RF trial.
4. Expand **Authorize**. Enter the independently observed frequency in Hz and actual configured TX power in dBm for each board. Review and explicitly confirm operating conditions. A missing observation blocks the trial. A pre-existing file release must be resolved separately.
5. The local session permits up to four submissions over 60 seconds. Confirm **Send real RF alert** once. The server rechecks the live sample, source, requested severity, both links, readbacks and private channel before using a rotating single-use ticket. Failure consumes a released attempt. No automatic retry occurs.
6. Expect SUBMITTED, then RF VERIFIED only on an exact independent callback within 30 seconds. Check HMAC, source, receiver, packet ID, distance and latency in history. Routing ACK is separate. A timeout is inconclusive about propagation. Stop on an unexpected result.
7. For CLEAR apply 300 cm and wait for CLEAR. Keep the same source, select CLEAR and confirm once. Verify the callback and remote panel separately. For natural expiry repeat WARNING and wait at least 12.5 seconds after reception without another send. The remote panel should become idle. Local severity remains independent.
8. Cancel the session. Cancellation prevents future releases and cannot recall an already submitted frame. Repeat with B as sender only after renewed review. Stop the worker and check ownership as in the run guide.

The one-use file procedure remains available for legacy test packets. The current-sample path requires the supervised session. Session audit and pair rows are bounded in memory. Record observations before shutdown. A new process starts with no browser session authorization.

```mermaid
sequenceDiagram
  participant Operator
  participant Pi as Pi runtime
  participant A as XIAO
  participant B as Heltec
  participant Driver
  Operator->>Pi: SIMULATED distance
  Pi->>Pi: RTE sampling, PRX confirmation and ALR outputs
  Operator->>Pi: Confirm one session trial
  Pi->>A: USB signed proximity frame in AVS1 text envelope
  A-->>B: Physical LoRa Meshtastic broadcast
  B->>Pi: Independent USB callback
  Pi->>Pi: Correlate bytes, identities, port, time and HMAC
  Pi->>Driver: RTE and ALR remote hold or CLEAR
```
