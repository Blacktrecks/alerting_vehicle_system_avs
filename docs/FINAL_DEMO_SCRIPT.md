# Final AVS demonstration

## Primary presentation · Phase 3E

Use `feature/avs-live-experience`. If a fallback is needed, follow the [branch and port instructions](RUN_PROFILES.md#local-release-and-fallback) and present the [five-step sequence](DEMO_SCRIPT.md#separate-five-step-demonstration) on Phase 3D.2. Verify native fullscreen on the presentation device before the session. The expanded page also works when the browser denies fullscreen.

1. Start `./scripts/start-avs.sh simulation`. Open the forwarded port at `/live/`. If authentication is enabled, use Settings → Access first. Check **SIMULATED**, both link labels and the 300 cm baseline after Reset.
2. Select **Guided demonstration** and 1×. Press **Present**, then **Play**. Explain that A represents the one Pi sensor pipeline on a schematic road. B is a receiving identity. Neither icon supplies a second range measurement.
3. Watch the front gap move toward 120, 60 and 20 cm. Read the actual classification after debounce. Describe the path from the sensor through MCD and RTE to PRX. The two architecture labels are illustrations. Point out the LED and buzzer commands. No physical output is expected.
4. Watch the impact marker and the priority change. The impact hold can end while proximity is still DANGER. Read the submission and pending state before reception. Select B, check the signature result, remote IMPACT and the timestamp in **Event timeline & telemetry**. The displayed SIMULATED latency includes the intentional stage delay.
5. Watch signed CLEAR, the return to 300 cm and local recovery. To show expiry separately, replay and pause after B receives the impact. Wait more than 12.5 real seconds. Observe expiry and resume for CLEAR. Use **Exit presentation** to restore navigation.
6. Select V2 and queue DANGER to demonstrate the Pi receiving a remote warning while the local reading is clear. Queue CLEAR from the same vehicle. Use **Network** for the position exercise below. **Drive** returns to the shared session. Reset and stop the isolated server with Ctrl+C.

The [recorded run](screenshots/phase3e/guided-2x.mp4) uses 2× playback. The detailed workspaces remain available for repeatable checks.

## Rehearsal with no bench hardware

1. Run `./scripts/start-avs.sh simulation` from the repository root. Open http://127.0.0.1:8033/ and authenticate under Settings → Access when configured.
2. Keep Driver Mode visible in a second window. Open Simulation Studio, select **Approach obstacle** and press Start. Follow 300, 120, 60 and 20 cm. Pause between actions or advance with Step. Reset restores the common starting state. The original five-step demonstration remains below the manual controls.
3. Choose **Collision**. Check the impact indication and output commands. Run **Remote hazard** and compare local CLEAR with the distinct V2 DANGER. **Hazard cleared** sends from the same virtual sender. **Multiple alerts** uses both virtual identities. Read the actual states before moving on.
4. Use **Radio loss** and **Radio recovery** to change the selected virtual peer's availability. Observe the scene strip. These scenarios leave the Pi's simulated modem connected. **Sensor unavailable** supplies no echo. Check the dash in place of a range.
5. In Vehicle Network select A, choose SIMULATED and Apply. Give B a MANUALLY CONFIGURED DEMO point such as 44.437, 26.101. Select **Fit Vehicles**, tap a marker and check its position source against the radio label. UNKNOWN has no marker. **Reset View** returns to the demo center. **Load OSM online** requests visible tiles only. Check attribution or continue on the offline grid. Switch to Schematic to explain the USB topology.
6. Keep the map visible alongside Radio Lab. Send SIMULATED text and a signed alert. Look for the brief dashed A–B link after each reception. Compare the TX and RX rows. The disposable pair test is separate from the Studio peers. Open Event Center and filter by vehicle and source. Export the visible observations.
7. In Validation run the RTE check and distinguish the current component results from the recorded software suite. Discuss the [evidence matrix](REQUIREMENTS_TRACEABILITY.md). Stop with Ctrl+C.

## Optional supervised bench segment

Phase 3D.1 RF acceptance remains BLOCKED without fresh independent frequency observations. Use the [hybrid procedure](HYBRID_DEMONSTRATION.md) only under confirmed conditions. Otherwise present [prior physical records](PHASE_3C_REPORT.md), explicitly dated and separate from the simulation. No GPIO demonstration is scheduled.
