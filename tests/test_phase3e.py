"""Release regressions use SIMULATED links or explicit doubles only."""
from unittest import TestCase
from unittest.mock import patch

from sim import radio_lab


class StagedPairTests(TestCase):
    def setUp(self):
        radio_lab.clear()
        self.addCleanup(radio_lab.clear)

    def test_submit_does_not_infer_reception(self):
        frame = radio_lab.submit_simulated("A", "B", "IMPACT", distance=20)
        tx, = radio_lab.history()
        self.assertEqual((tx["direction"], tx["outcome"]), ("TX", "SENT"))
        status, rx = radio_lab.receive_simulated(frame)
        self.assertEqual(status, 200)
        self.assertEqual(rx["test_id"], tx["test_id"])
        self.assertEqual(rx["signature"], "VALID")
        self.assertEqual(rx["payload"]["distance_cm"], 20)

    def test_invalid_frame_cannot_create_a_warning(self):
        frame = radio_lab.submit_simulated("A", "B", "WARNING", distance=60)
        frame["raw"] = b"invalid"
        status, result = radio_lab.receive_simulated(frame)
        self.assertEqual(status, 504)
        self.assertEqual(result["outcome"], "TIMEOUT")
        self.assertFalse(any(row["direction"] == "RX" for row in radio_lab.history()))
