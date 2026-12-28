import unittest
from unittest.mock import patch

from django.test import Client
from sim import radio_lab as lab


class LabTests(unittest.TestCase):
    def tearDown(self):
        lab.clear()

    def request(self, **kwargs):
        return lab.run(dict({"source": "A", "dest": "B", "mode": "SIMULATED",
                             "kind": "TEXT", "text": "test"}, **kwargs))

    def test_denials(self):
        for args in (dict(dest="A"), dict(source=[]), dict(kind="ROAD"),
                     dict(text=" "), dict(text="ü"*101), dict(mode="auto")):
            self.assertEqual(self.request(**args)[0], 400)
        for kind in ("TEXT", "CLEAR", "IMPACT"):
            self.assertEqual(self.request(kind=kind, mode="RF")[0], 409)
        self.assertEqual(lab.history(), [])

    @patch("sdc.meshtastic_link.MeshtasticLink.transmit_test")
    def test_isolation_and_shutdown(self, send):
        for src, dst, kind in (("A","B","TEXT"), ("B","A","CLEAR"), ("A","B","IMPACT")):
            status, row = self.request(source=src, dest=dst, kind=kind)
            self.assertEqual(status, 200)
            self.assertEqual((row["source"], row["dest"], row["provenance"]), (src,dst,"SIMULATED"))
            self.assertEqual(row["signature"], None if kind == "TEXT" else "VALID")
            self.assertIsNone(row["packet_id"])
            self.assertEqual(row["direction"], "RX")
            self.assertEqual(lab.history()[1]["test_id"], row["test_id"])
        send.assert_not_called()
        lab.clear()
        self.assertFalse(lab.history())

    def test_failure_and_timeout(self):
        with patch("sdc.transport_sim.SimulatedTransport.inject_rx"):
            self.assertEqual(self.request()[1]["outcome"], "TIMEOUT")
        with patch("sdc.transport_sim.SimulatedTransport.send_packet", return_value=0):
            self.assertEqual(self.request()[1]["outcome"], "FAILED")

    def test_missing_and_incompatible(self):
        self.assertEqual(lab.inventory([])["compatibility"], "UNKNOWN")
        links = [dict(connected=True, owned=True, transport="serial", simulated=False,
                      device=dict(node=node, region="EU_868", preset="LONG_FAST", channels=[node]))
                 for node in lab.IDS.values()]
        self.assertEqual(lab.inventory(links)["compatibility"], "INCOMPATIBLE")
        links[0]["owned"] = False
        self.assertEqual(lab.inventory(links)["compatibility"], "UNKNOWN")

    def test_csrf(self):
        response = Client(enforce_csrf_checks=True).post("/api/radio-lab/", {})
        self.assertEqual(response.status_code, 403)

    def test_passive_observation_excludes_foreign_sessions(self):
        from sdc.pair_monitor import observe
        event = {"from": lab.IDS["A"], "to": lab.IDS["B"], "id": 41, "via_mqtt": True,
                 "portnum": 1, "text": "test", "rssi": None, "snr": 0, "ts": "fixture"}
        observe(event, lab.IDS["A"], 1)
        self.assertFalse(lab.history())
        observe(event, lab.IDS["B"], 1)
        row, = lab.history()
        self.assertEqual((row["provenance"], row["outcome"], row["snr"]), ("MQTT", "UNVERIFIED", 0))

    def test_token_and_runtime_shutdown(self):
        from app import node
        with patch.dict("os.environ", DASHBOARD_TOKEN="fixture", MCD_SIMULATE="1"):
            client = Client()
            path = "/api/radio-lab/"
            self.assertEqual(client.post(path, {}).status_code, 401)
            node.NODE_vStart()
            try:
                params = dict(source="A", dest="B", kind="CLEAR", mode="SIMULATED")
                response = client.post(path, params, HTTP_X_DASHBOARD_TOKEN="fixture")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(client.get(path).json()["history"][0]["signature"], "VALID")
            finally:
                node.NODE_vStop()
            self.assertFalse(lab.history())
