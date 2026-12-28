"""Owner-thread controls with mocked radios only."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch, Mock

from sim import supervision as gate, radio_lab
from sdc import pair_monitor as monitor


class SessionTests(TestCase):
    def setUp(self):
        self.links = [SimpleNamespace(expected=node, info=lambda: {"traffic": {"last_connection": 1}})
                      for node in monitor.IDS.values()]
        self.request = dict(source="A", dest="B", kind="WARNING", mode="RF", confirm=True, broadcast=True)
        self.addCleanup(gate.close)
        self.addCleanup(monitor.clear)
        self.check = self.enterContext(patch.object(gate, "approved_trial", return_value=Mock()))
        self.enterContext(patch.object(gate, "APPROVAL", Mock(exists=lambda: False)))
        self.assertEqual(gate.control(dict(action="open", confirmed=True), self.links)[0], 200)

    def test_limit_replay_and_confirmation(self):
        for _ in range(gate.MAX_TRIALS):
            p = dict(self.request, ticket=gate.status(self.links)["ticket"])
            self.assertIsNone(gate.consume(self.links, dict(p, confirm=False)))
            self.assertTrue(gate.consume(self.links, p))
            self.assertIsNone(gate.consume(self.links, p))
        self.assertIsNone(gate.status(self.links))

    def test_cancel(self):
        gate.control(dict(action="cancel"), self.links)
        self.assertIsNone(gate.status(self.links))

    def test_disconnect(self):
        self.assertIsNone(gate.status(self.links[:1]))
        self.assertIsNone(gate.status(self.links))

    def test_expiry(self):
        with patch.object(gate, "monotonic", return_value=float("inf")):
            self.assertIsNone(gate.status(self.links))

    def test_hybrid(self):
        p = dict(self.request, hybrid=True, cm=60, ticket=gate.status(self.links)["ticket"])
        sample = dict(sample_age_ms=10, running=True, output_source="SIMULATED", sensor_status="VALID",
                      mesh=dict(simulated=False), impact=False, level=2, distance_cm=60)
        for changes in (dict(level=0), dict(output_source="GPIO"), dict(sensor_status="STALE")):
            self.assertEqual(radio_lab.run(p, self.links, sample=dict(sample, **changes))[0], 409)
        self.check.return_value.transmit_test.return_value = (14, 123)
        status, tx = radio_lab.run(p, self.links, sample=sample)
        self.assertEqual(status, 202)
        self.assertEqual(tx["payload"]["distance_cm"], 60)
        self.assertEqual(tx["source"], monitor.IDS["A"])
        with patch.object(monitor, "monotonic", return_value=float("inf")):
            self.assertEqual(monitor.history()[0]["outcome"], "TIMEOUT")
