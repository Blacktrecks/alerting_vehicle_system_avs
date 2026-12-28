"""Mocked callbacks only. Hardware evidence is recorded separately."""
import os
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from app.alr import AlertManager
from sdc import pair_monitor as monitor
from sdc.meshtastic_link import MeshtasticLink


class PairTests(TestCase):
    def setUp(self):
        monitor.clear()
        self.addCleanup(monitor.clear)
        self.a, self.b = monitor.IDS.values()

    def link(self, node):
        link = MeshtasticLink(port="/dev/null", simulated=False, expected=node)
        link._lease = Mock()
        link._iface = SimpleNamespace(myInfo=SimpleNamespace(my_node_num=int(node[1:], 16)))
        return link

    def send(self, src, dest, kind, packet_id):
        tx = Mock()
        tx.transmit_test.return_value = (14, packet_id)
        monitor.start(tx, src, dest, kind, "")
        raw = tx.transmit_test.call_args.args[1]
        return dict(id=packet_id, fromId=monitor.IDS[src], toId=monitor.IDS[dest],
                    decoded=dict(portnum="PRIVATE_APP", payload=raw), rxSnr=0)

    def test_both_directions_signature_expiry_and_clear(self):
        manager = AlertManager()
        for src, dst in ("AB", "BA"):
            receiver = self.link(monitor.IDS[dst])
            for i, kind in enumerate(("WARNING", "CLEAR")):
                packet = self.send(src, dst, kind, i+1)
                receiver._on_receive(packet, object())
                receiver._on_receive(dict(packet, viaMqtt=True), receiver._iface)
                raw = packet["decoded"]["payload"]
                bad = dict(packet["decoded"], payload=raw[:-1] + bytes([raw[-1] ^ 1]))
                receiver._on_receive(dict(packet, decoded=bad), receiver._iface)
                self.assertIsNone(receiver.recv_alert())
                self.assertEqual(monitor.history()[0]["signature"], "INVALID")
                receiver._on_receive(packet, receiver._iface)
                receiver._on_receive(packet, receiver._iface)
                alert = receiver.recv_alert()
                self.assertIsNone(receiver.recv_alert())
                self.assertEqual(alert["node"], int(monitor.IDS[src][1:], 16))
                self.assertEqual(alert["receiver"], monitor.IDS[dst])
                manager.on_remote(i * 500, alert, "mesh")
                self.assertEqual(manager.remote_level(i * 500), monitor.LEVELS[kind])
                self.assertEqual(manager.remote_level(13000), 0)

    def test_encrypted_and_routing_are_not_delivery(self):
        tx = self.link(self.a)
        tx._iface.sendText = Mock(return_value=SimpleNamespace(id=73))
        monitor.start(tx, "A", "B", "TEXT", "test")
        route = dict(fromId=self.b, toId=self.a, id=22, encrypted="opaque")
        tx._on_receive(route, tx._iface)
        self.assertEqual(tx._metrics["encrypted"], 1)
        route.pop("encrypted")
        route["decoded"] = dict(portnum="ROUTING_APP", requestId=73, routing={"errorReason":"NONE"})
        tx._on_receive(route, tx._iface)
        self.assertEqual(monitor.history()[0]["outcome"], "ACKNOWLEDGED")
        self.assertTrue(monitor.busy())

    def test_identity_change_and_recovery(self):
        link = MeshtasticLink(port="/dev/null", simulated=False, expected=self.a)
        wrong, right = Mock(), Mock()
        wrong.myInfo.my_node_num = int(self.b[1:], 16)
        right.myInfo.my_node_num = int(self.a[1:], 16)
        right.getMyNodeInfo.return_value = {"user": {"id": self.a}}
        with patch.object(link, "_connect_blocking", side_effect=[wrong, right, right]):
            self.addCleanup(link.disconnect)
            self.assertFalse(link.connect())
            wrong.close.assert_called_once()
            link._retry_at = 0
            self.assertTrue(link.connect())
            right.isConnected.is_set.side_effect = [False, True, True]
            link.retry()
            link._worker.join(1)
            self.assertEqual(link._metrics["reconnects"], 1)

    @patch.dict(os.environ, AVS_XIAO_PORT="/dev/null", MCD_SIMULATE="1")
    def test_simulation_never_attaches_physical_peer(self):
        self.assertIsNone(MeshtasticLink(modem=True).peer)

    def test_broadcast_requires_opposite_receiver_and_matching_address(self):
        tx, rx = self.link(self.a), self.link(self.b)
        tx._iface.sendText = Mock(return_value=SimpleNamespace(id=85))
        monitor.start(tx, "A", "B", "TEXT", "test", broadcast=True)
        tx._iface.sendText.assert_called_once_with("test", destinationId="^all", wantAck=False)
        packet = {"from": int(self.a[1:], 16), "to": 0xffffffff, "id": 85,
                  "decoded": {"portnum": "TEXT_MESSAGE_APP", "text": "test", "payload": b"test"}}
        tx._on_receive(packet, tx._iface)
        rx._on_receive(dict(packet, to=int(self.b[1:], 16)), rx._iface)
        self.assertTrue(monitor.busy())
        rx._on_receive(packet, rx._iface)
        self.assertFalse(monitor.busy())
        self.assertTrue(monitor.history()[0]["broadcast"])
        self.assertEqual(monitor.history()[0]["outcome"], "RF VERIFIED")

    def test_late_delivery_does_not_enter_driver(self):
        rx = self.link(self.b)
        packet = self.send("A", "B", "DANGER", 51)
        with patch("sdc.pair_monitor.monotonic", return_value=float("inf")):
            rx._on_receive(packet, rx._iface)
        self.assertIsNone(rx.recv_alert())
        self.assertIn("TIMEOUT", [row["outcome"] for row in monitor.history()])

    def test_driver_step_uses_peer_receiver_and_expiration(self):
        from app.alr import ALR_vStep
        from rte import RTE_u8ReadRemoteAlertLevel
        b, a = self.link(self.b), self.link(self.a)
        b.peer = a
        manager = AlertManager()
        with patch("rte._mesh", b), patch("rte._zigbee", None), \
                patch("app.alr.RTE_vSetLed"), patch("app.alr.RTE_vSetBuzzer"):
            packet = self.send("B", "A", "DANGER", 103)
            ALR_vStep(manager, 100, 0, False, 300)
            self.assertEqual(RTE_u8ReadRemoteAlertLevel(), 0)
            a._on_receive(packet, a._iface)
            ALR_vStep(manager, 200, 0, False, 300)
            self.assertEqual(RTE_u8ReadRemoteAlertLevel(), 3)
            self.assertEqual(manager.last_remote["receiver"], self.a)
            ALR_vStep(manager, 12700, 0, False, 300)
            self.assertEqual(RTE_u8ReadRemoteAlertLevel(), 0)
