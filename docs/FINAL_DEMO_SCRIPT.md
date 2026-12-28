# Final AVS demonstration

## Rehearsal with no bench hardware

1. Run `./scripts/start-avs.sh simulation` from the repository root. Open http://127.0.0.1:8033/ and authenticate under Settings → Access when configured.
2. Keep Driver Mode visible in a second window. Open Simulation Studio, select **Approach obstacle** and press Start. Follow 300, 120, 60 and 20 cm. Pause between actions or advance with Step. Reset restores the common starting state. The original five-step demonstration remains below the manual controls.
3. Choose **Collision**. Check the impact indication and output commands. Run **Remote hazard** and compare local CLEAR with the distinct V2 DANGER. **Hazard cleared** sends from the same virtual sender. **Multiple alerts** uses both virtual identities. Read the actual states before moving on.
4. Use **Radio loss** and **Radio recovery** to change the selected virtual peer's availability. Observe the scene strip. These scenarios leave the Pi's simulated modem connected. **Sensor unavailable** supplies no echo. Check the dash in place of a range.
5. In Vehicle Network select A, choose SIMULATED and Apply. Give B a MANUALLY CONFIGURED DEMO point such as 44.437, 26.101. Explain the radio labels, positions and USB topology separately. Switch to Schematic.
6. In Radio Lab send SIMULATED text and a signed alert. Compare the TX and RX rows. The disposable pair test is separate from the Studio peers. Open Event Center and filter by vehicle and source. Export the visible observations.
7. In Validation run the RTE check and distinguish the current component results from the recorded software suite. Discuss the [evidence matrix](REQUIREMENTS_TRACEABILITY.md). Stop with Ctrl+C.

## Optional supervised bench segment

Use the [hybrid procedure](HYBRID_DEMONSTRATION.md) only under confirmed conditions. Otherwise present [prior physical records](PHASE_3C_REPORT.md), explicitly dated and separate from the simulation. No GPIO demonstration is scheduled.
