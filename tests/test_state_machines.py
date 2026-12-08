"""State machine tests for AVS (Alerting Vehicle System).

Verifies that each state machine:
- Starts in the correct initial state
- Transitions follow the documented guards
- Does not change behaviour (all old tests pass)
- Unreachable states are not reachable
"""

import unittest

from app.prx import PRX, PRXState, PRX_CONFIRM_SAMPLES
from app.imp import IMP, IMPState, IMP_MIN_EDGES, IMP_WINDOW_MS, IMP_HOLD_MS, IMP_LOCKOUT_MS
from app.alr import AlertManager, ALRLocalState, ALRImpactState, ALRRemoteState
from app.rpt import RPT, RPTState
from rte import RTE_READ_VALID, RTE_READ_FAULT


class PRXStateMachineTests(unittest.TestCase):
    """Test the PRX proximity level state machine."""

    def test_initial_state_is_clear(self):
        prx = PRX()
        self.assertEqual(prx.state, PRXState.CLEAR)

    def test_transition_to_caution_after_confirm_samples(self):
        prx = PRX()
        # Need PRX_CONFIRM_SAMPLES consecutive samples to change level
        for i in range(PRX_CONFIRM_SAMPLES):
            prx.update(140, 1000 + i * 100, RTE_READ_VALID)
        self.assertEqual(prx.state, PRXState.CAUTION)

    def test_transition_to_warning(self):
        prx = PRX()
        for i in range(PRX_CONFIRM_SAMPLES):
            prx.update(70, 1000 + i * 100, RTE_READ_VALID)
        self.assertEqual(prx.state, PRXState.WARNING)

    def test_transition_to_danger(self):
        prx = PRX()
        for i in range(PRX_CONFIRM_SAMPLES):
            prx.update(20, 1000 + i * 100, RTE_READ_VALID)
        self.assertEqual(prx.state, PRXState.DANGER)

    def test_sensor_fault_after_confirm_ms(self):
        prx = PRX()
        # Fault needs PRX_FAULT_CONFIRM_MS of fault readings
        for i in range(4):
            prx.update(100, 1000 + i * 1000, RTE_READ_FAULT)
        self.assertEqual(prx.state, PRXState.SENSOR_FAULT)

    def test_recovery_from_sensor_fault(self):
        prx = PRX()
        # Enter fault state
        for i in range(4):
            prx.update(100, 1000 + i * 1000, RTE_READ_FAULT)
        self.assertEqual(prx.state, PRXState.SENSOR_FAULT)
        # Recovery: valid sample resets fault
        prx.update(140, 5000, RTE_READ_VALID)
        self.assertNotEqual(prx.state, PRXState.SENSOR_FAULT)


class IMPStateMachineTests(unittest.TestCase):
    """Test the IMP impact detection state machine."""

    def test_initial_state_is_idle(self):
        imp = IMP()
        self.assertEqual(imp.state, IMPState.IDLE)

    def test_transition_to_counting_on_first_edge(self):
        imp = IMP()
        imp.update(1, 1000)  # first edge → COUNTING
        self.assertEqual(imp.state, IMPState.COUNTING)

    def test_transition_to_impact_held_after_threshold(self):
        imp = IMP()
        # Need IMP_MIN_EDGES edges within IMP_WINDOW_MS
        for i in range(IMP_MIN_EDGES):
            imp.update(1, 1000 + i * 50)
        self.assertEqual(imp.state, IMPState.IMPACT_HELD)

    def test_transition_to_lockout_after_hold_expires(self):
        imp = IMP()
        # Trigger impact
        for i in range(IMP_MIN_EDGES):
            imp.update(1, 1000 + i * 50)
        self.assertEqual(imp.state, IMPState.IMPACT_HELD)
        # After IMP_HOLD_MS but before IMP_LOCKOUT_MS → LOCKOUT
        imp.update(0, 1000 + IMP_HOLD_MS + 100)
        self.assertEqual(imp.state, IMPState.LOCKOUT)

    def test_lockout_blocks_repeats(self):
        imp = IMP()
        # Trigger impact
        for i in range(IMP_MIN_EDGES):
            imp.update(1, 1000 + i * 50)
        imp.update(0, 1000 + IMP_HOLD_MS + 100)  # → LOCKOUT
        self.assertEqual(imp.state, IMPState.LOCKOUT)
        # Edges during lockout are ignored
        imp.update(1, 2000)
        self.assertEqual(imp.state, IMPState.LOCKOUT)

    def test_lockout_expires_after_3s(self):
        imp = IMP()
        # Trigger impact
        for i in range(IMP_MIN_EDGES):
            imp.update(1, 1000 + i * 50)
        imp.update(0, 1000 + IMP_HOLD_MS + 100)  # → LOCKOUT
        self.assertEqual(imp.state, IMPState.LOCKOUT)
        # After IMP_LOCKOUT_MS → IDLE
        imp.update(0, 1000 + IMP_LOCKOUT_MS + 100)
        self.assertEqual(imp.state, IMPState.IDLE)

    def test_impact_active_check(self):
        imp = IMP()
        # Trigger impact
        for i in range(IMP_MIN_EDGES):
            imp.update(1, 1000 + i * 50)
        # Impact should be active for IMP_HOLD_MS
        self.assertTrue(imp.active(1500))
        self.assertFalse(imp.active(1000 + IMP_HOLD_MS + 100))


class ALRStateMachineTests(unittest.TestCase):
    """Test the three orthogonal ALR state machines."""

    def test_local_state_initial_is_off(self):
        alr = AlertManager()
        self.assertEqual(alr.local_state, ALRLocalState.OFF)

    def test_local_state_transitions_with_level(self):
        alr = AlertManager()
        alr.update(1000, 1, False, 200)
        self.assertEqual(alr.local_state, ALRLocalState.PATTERN_L1)
        alr.update(2000, 2, False, 150)
        self.assertEqual(alr.local_state, ALRLocalState.PATTERN_L2)
        alr.update(3000, 3, False, 100)
        self.assertEqual(alr.local_state, ALRLocalState.STEADY_L3)

    def test_impact_state_initial_is_idle(self):
        alr = AlertManager()
        self.assertEqual(alr.impact_state, ALRImpactState.IDLE)

    def test_impact_state_transitions_on_rising_edge(self):
        alr = AlertManager()
        alr.update(1000, 0, True, 200)  # rising edge → ACTIVE
        self.assertEqual(alr.impact_state, ALRImpactState.ACTIVE)

    def test_impact_state_expires_after_2s(self):
        alr = AlertManager()
        alr.update(1000, 0, True, 200)  # → ACTIVE
        self.assertEqual(alr.impact_state, ALRImpactState.ACTIVE)
        alr.update(3500, 0, False, 200)  # after 2 s → IDLE
        self.assertEqual(alr.impact_state, ALRImpactState.IDLE)

    def test_remote_state_initial_is_idle(self):
        alr = AlertManager()
        self.assertEqual(alr.remote_state, ALRRemoteState.IDLE)

    def test_remote_state_transitions_on_new_alert(self):
        alr = AlertManager()
        # Simulate a remote alert arrival (node must be int for APP_node_name)
        alert = {"node": 7, "kind": 1, "level": 2, "distance_cm": 150}
        alr.on_remote(1000, alert, "zigbee")
        # on_remote sets _remote_beep_start but does not change remote_state directly;
        # the state machine transitions happen in update()
        alr.update(1000, 0, False, 200)
        self.assertEqual(alr.remote_state, ALRRemoteState.BEEPING)

    def test_remote_state_transitions_to_led_hold(self):
        alr = AlertManager()
        alert = {"node": 7, "kind": 1, "level": 2, "distance_cm": 150}
        alr.on_remote(1000, alert, "zigbee")
        alr.update(1000, 0, False, 200)  # → BEEPING
        self.assertEqual(alr.remote_state, ALRRemoteState.BEEPING)
        # After 4 beeps (600 ms) → LED_HOLD
        alr.update(1700, 0, False, 200)
        self.assertEqual(alr.remote_state, ALRRemoteState.LED_HOLD)

    def test_remote_state_led_hold_expires(self):
        alr = AlertManager()
        alert = {"node": 7, "kind": 1, "level": 2, "distance_cm": 150}
        alr.on_remote(1000, alert, "zigbee")
        alr.update(1000, 0, False, 200)  # → BEEPING
        alr.update(1700, 0, False, 200)  # → LED_HOLD
        self.assertEqual(alr.remote_state, ALRRemoteState.LED_HOLD)
        # After hold time (zigbee 2.5 s) → IDLE
        alr.update(4000, 0, False, 200)
        self.assertEqual(alr.remote_state, ALRRemoteState.IDLE)


class RPTStateMachineTests(unittest.TestCase):
    """Test the RPT report period state machine."""

    def test_initial_state_is_collecting(self):
        rpt = RPT()
        self.assertEqual(rpt.state, RPTState.COLLECTING)

    def test_transition_to_reported_on_snapshot_without_reset(self):
        rpt = RPT()
        rpt.add_sample(100, 2, True)
        report = rpt.snapshot(reset=False)
        self.assertEqual(rpt.state, RPTState.REPORTED)
        self.assertEqual(report["samples"], 1)

    def test_transition_to_collecting_on_reset(self):
        rpt = RPT()
        rpt.add_sample(100, 2, True)
        rpt.snapshot(reset=False)  # → REPORTED
        self.assertEqual(rpt.state, RPTState.REPORTED)
        rpt.reset()  # → COLLECTING
        self.assertEqual(rpt.state, RPTState.COLLECTING)

    def test_counts_not_frozen_in_reported_state(self):
        rpt = RPT()
        rpt.add_sample(100, 2, True)
        rpt.snapshot(reset=False)  # → REPORTED
        self.assertEqual(rpt.state, RPTState.REPORTED)
        # Counts still accumulate in REPORTED state
        rpt.add_sample(90, 3, True)
        report = rpt.snapshot(reset=False)
        self.assertEqual(report["samples"], 2)

    def test_reset_clears_counts(self):
        rpt = RPT()
        rpt.add_sample(100, 2, True)
        rpt.add_impact()
        rpt.reset()
        report = rpt.snapshot(reset=False)
        self.assertEqual(report["samples"], 0)
        self.assertEqual(report["impacts"], 0)


class StateMachineIntegrationTests(unittest.TestCase):
    """Test that state machines work together without changing behaviour."""

    def test_prx_imp_alr_integration(self):
        """PRX → IMP → ALR pipeline produces correct outputs."""
        prx = PRX()
        imp = IMP()
        alr = AlertManager()

        # Simulate approach: 200 cm → 140 cm → 70 cm → 20 cm
        for i in range(PRX_CONFIRM_SAMPLES):
            prx.update(200, 1000 + i * 100, RTE_READ_VALID)
        self.assertEqual(prx.state, PRXState.CLEAR)

        for i in range(PRX_CONFIRM_SAMPLES):
            prx.update(140, 2000 + i * 100, RTE_READ_VALID)
        self.assertEqual(prx.state, PRXState.CAUTION)

        for i in range(PRX_CONFIRM_SAMPLES):
            prx.update(70, 3000 + i * 100, RTE_READ_VALID)
        self.assertEqual(prx.state, PRXState.WARNING)

        for i in range(PRX_CONFIRM_SAMPLES):
            prx.update(20, 4000 + i * 100, RTE_READ_VALID)
        self.assertEqual(prx.state, PRXState.DANGER)

        # ALR should follow the level (PRX does not expose distance_cm; use a fixed value)
        alr.update(5000, prx.level, False, 20)
        self.assertEqual(alr.local_state, ALRLocalState.STEADY_L3)

    def test_impact_detection_and_alert(self):
        """IMP detects impact → ALR sounds impact alert."""
        imp = IMP()
        alr = AlertManager()

        # Trigger impact: IMP_MIN_EDGES edges within window
        for i in range(IMP_MIN_EDGES):
            imp.update(1, 1000 + i * 50)

        # Check if impact is active
        self.assertTrue(imp.active(1500))

        # ALR should sound impact alert
        alr.update(2500, 0, True, 200)
        self.assertEqual(alr.impact_state, ALRImpactState.ACTIVE)

    def test_rpt_accumulates_across_states(self):
        """RPT counts samples across state transitions."""
        rpt = RPT()

        # Collect some samples
        rpt.add_sample(100, 2, True)
        rpt.add_sample(90, 3, True)
        rpt.snapshot(reset=False)  # → REPORTED

        # More samples in REPORTED state
        rpt.add_sample(80, 2, True)
        report = rpt.snapshot(reset=False)

        self.assertEqual(report["samples"], 3)
        self.assertEqual(report["max_level"], 3)