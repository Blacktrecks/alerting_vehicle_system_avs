import os
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

import rte
from app import node
from mcd import config, ownership
from sdc import MeshtasticLink, ZigbeeLink
from web import api


class OwnershipTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, MCD_SIMULATE="1")
        env.start()
        self.addCleanup(env.stop)
        node.NODE_vStop()
        rte.RTE_vSetMode(None)
        self.addCleanup(node.NODE_vStop)

    def test_alias_across_processes(self):
        with tempfile.TemporaryDirectory() as root:
            alias = root + "/by-id"
            os.symlink(root + "/tty", alias)
            with ownership.acquire(alias):
                with self.assertRaises(OSError):
                    ownership.acquire(root + "/tty")
                child = subprocess.run([sys.executable, "-c",
                    "from mcd.ownership import acquire; import sys; acquire(sys.argv[1])", alias],
                    capture_output=True)
                self.assertIn(b"resource busy", child.stderr)
            ownership.acquire(alias).close()
            with patch.dict(os.environ, MESHTASTIC_PORT=alias, ZIGBEE_PORT=root + "/tty"):
                for channel in config.usb_channels():
                    self.assertIn("conflict", config.serial_error(channel))

    def test_unidentified_zigbee_disabled(self):
        with patch.object(config, "detect_port", return_value=None), patch.dict(os.environ, ZIGBEE_PORT="", MCD_ZIGBEE_PORT=""):
            link = ZigbeeLink(simulated=False)
            with patch.object(link.transport, "open") as opening:
                self.assertFalse(link.connect())
                opening.assert_not_called()

    def test_timeout_cancel_and_concurrent_connect(self):
        link = MeshtasticLink(host="fixture", simulated=False)
        wait = threading.Event()
        iface = Mock()
        def delayed():
            wait.wait(1)
            return iface
        with patch.object(link, "_connect_blocking", side_effect=delayed) as opening:
            self.assertFalse(link.connect(timeout=0.01))
            self.assertFalse(link.connect())
            wait.set()
            link.disconnect()
            opening.assert_called_once()
            iface.close.assert_called_once()
            self.assertFalse(link.is_connected())

    def test_retry_backoff_duplicate_and_shutdown(self):
        link = MeshtasticLink(host="fixture", simulated=False)
        iface = Mock()
        with patch.object(link, "_connect_blocking", side_effect=[OSError(), iface]) as opening:
            self.assertFalse(link.connect())
            self.assertFalse(link.connect())
            self.assertEqual(opening.call_count, 1)
            link._retry_at = 0
            link.retry()
            link._worker.join(timeout=1)
            self.assertFalse(link._worker.is_alive())
            self.assertTrue(link.is_connected())
            self.assertTrue(link.connect())
            self.assertEqual(opening.call_count, 2)
            link.disconnect()
            iface.close.assert_called_once()

    def test_refusal_keeps_runtime_and_commands_run_on_owner(self):
        node.NODE_vStart()
        owner = node.execute(threading.current_thread)
        self.assertIsNot(owner, threading.current_thread())
        self.assertEqual(api.set_mode("bad", True)[0], 409)
        self.assertIs(node.execute(threading.current_thread), owner)
        node.NODE_vStop()
        self.assertFalse(owner.is_alive())
        node.NODE_vStart()
        self.assertIsNot(node.execute(threading.current_thread), owner)

    def test_mixed_sensor_cannot_transmit(self):
        real = Mock(simulated=False)
        with patch.object(rte, "_mesh", real):
            self.assertEqual(rte.RTE_u16SendMeshAlert(1, 3, 10), 0)
            real.send_alert.assert_not_called()
