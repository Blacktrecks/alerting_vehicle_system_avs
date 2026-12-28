"""Release regressions use SIMULATED links or explicit doubles only."""
import os
import re
import time
from unittest import TestCase
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from app import node
from sim import radio_lab
from web import api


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


@override_settings(ALLOWED_HOSTS=["testserver"])
class PlaybackTests(SimpleTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, MCD_SIMULATE="1", MCD_RADIO_SIMULATE="1",
                                     MCD_GPIO_ENABLED="0", MCD_HW_TESTS="0", DASHBOARD_TOKEN=""))
        node.NODE_vStop()
        node.NODE_vStart()
        self.addCleanup(node.NODE_vStop)

    def command(self, action, status=200, **kw):
        response = self.client.post("/api/live/", dict(action=action, **kw), content_type="application/json")
        self.assertEqual(response.status_code, status, response.content[:120])
        return response.json()

    def read(self):
        return self.client.get("/api/live/").json()

    def wait(self, **expected):
        end = time.monotonic() + 2
        while time.monotonic() < end:
            if all(api.state()[k] == v for k, v in expected.items()):
                return
            time.sleep(.04)
        self.fail(str(expected))

    def test_clock_and_other_page(self):
        self.command("play", scene="Approach obstacle", speed=4)
        time.sleep(.24)
        paused = self.command("pause")
        self.assertGreater(paused["elapsed"], .4)
        time.sleep(.24)
        self.assertEqual(self.read()["playback"], paused)
        self.command("step")
        self.wait(distance_cm=120, level=1)
        self.command("resume")
        self.assertEqual(self.client.post("/api/sim/distance/", dict(distance_cm=60)).status_code, 200)
        self.wait(distance_cm=60, level=2)
        self.assertEqual(self.read()["playback"]["status"], "stopped")
        self.command("reset")
        self.wait(distance_cm=300, level=0)

    def test_step_finishes_interrupted_approach_before_changing_stage(self):
        self.command("play", scene="Approach obstacle", speed=4, rate=25)
        end = time.monotonic() + 2
        while time.monotonic() < end and not self.read()["playback"]["closing"]:
            time.sleep(.04)
        self.assertEqual(self.command("pause")["stage"], "caution")
        self.assertEqual(self.command("step")["stage"], "caution")
        self.wait(distance_cm=120, level=1)
        self.assertEqual(self.command("step")["stage"], "warning")
        self.wait(distance_cm=60, level=2)

    def test_stale_tab_cannot_replace_shared_playback(self):
        self.command("play", scene="Approach obstacle")
        self.command("pause")
        paused = self.command("step")
        self.wait(distance_cm=120, level=1)
        self.command("play", 409, scene="Approach obstacle")
        self.command("step", 409, scene="Collision")
        self.assertEqual(self.read()["playback"], paused)
        self.assertEqual(self.read()["distance_cm"], 120)
        self.command("stop")
        self.command("play", scene="Collision")
        self.wait(impact=1)

    def test_invalid_requests(self):
        for bad in (dict(speed=True), dict(speed=8), dict(scene=[]), dict(vehicle="B"), dict(radio="RF")):
            self.command("play", 400, **bad)
        self.command("resume", 409)
        with patch.dict(os.environ, DASHBOARD_TOKEN="private"):
            self.command("play", 401)
        with patch("web.playback.SIM_bSensorsSimulated", return_value=False):
            self.command("play", 409)
            self.command("reset", 409)

    def test_guided_packet_and_expiry(self):
        for index in range(1, 13):
            p = self.command("step", scene="Guided demonstration")
            self.assertEqual(p["index"], index)
            if index == 5:
                self.wait(level=3, distance_cm=20)
            elif index == 6:
                self.wait(impact=1)
                time.sleep(.15)
            elif index == 8:
                self.assertEqual(self.read()["history"][0]["direction"], "TX")
                self.assertEqual(p["remote"], 0)
            elif index == 9:
                self.assertEqual(p["remote"], 3)
                self.assertEqual(self.client.get("/api/network/").json()["guided_remote"], 3)
                with patch("web.playback.now_ms", return_value=10**14):
                    self.assertEqual(self.read()["playback"]["remote"], 0)
                self.assertEqual(p["receipt"]["payload"]["distance_cm"], 20)
            elif index == 11:
                self.assertEqual(p["remote"], 0)
                self.assertEqual(p["receipt"]["kind"], "CLEAR")
        self.command("stop")
        self.command("reset")
        self.assertIsNone(self.read()["playback"]["receipt"])
        self.assertEqual(self.client.get("/api/network/").json()["guided_remote"], 0)
        self.assertEqual(len(self.read()["history"]), 4)

    def test_ten_scenarios(self):
        from web.playback import SCENES, GUIDED
        self.assertEqual(len(SCENES), 11)
        for name, steps in SCENES.items():
            if name == GUIDED:
                continue
            with self.subTest(scene=name):
                self.command("reset", scene=name)
                for index in range(len(steps)):
                    self.assertEqual(self.command("step")["index"], index + 1)
                    if name in ("Remote hazard", "Hazard cleared", "Multiple alerts"):
                        self.wait(remote_level={"Remote hazard": [3], "Hazard cleared": [3, 0],
                                                "Multiple alerts": [2, 3]}[name][index])
                if name.startswith("Radio"):
                    self.assertEqual(self.read()["vehicles"]["V2"]["available"], name == "Radio recovery")
                if name == "Sensor unavailable":
                    self.wait(sensor_status="NO_TARGET")
                if name == "Collision":
                    self.wait(impact=1)

    def test_hybrid_never_controls_radios(self):
        node.NODE_vStop()
        self.enterContext(patch.dict(os.environ, MCD_SIMULATE="0", MCD_GPIO_ENABLED="sim",
                                     MCD_RADIO_SIMULATE="0"))
        self.enterContext(patch("rte.acquire_runtime"))
        mesh = self.enterContext(patch("rte.MeshtasticLink")).return_value
        zigbee = self.enterContext(patch("rte.ZigbeeLink")).return_value
        for link in (mesh, zigbee, mesh.peer):
            link.simulated = False
            link.info.return_value = dict(simulated=False, connected=True)
            link.recv_alert.return_value = None
        node.NODE_vStart()
        self.command("play", 409, scene="Remote hazard")
        self.command("play", speed=4, rate=100)
        self.command("pause")
        self.command("resume")
        end = time.monotonic() + 7
        while time.monotonic() < end and not self.read()["playback"]["supervise"]:
            time.sleep(.1)
        self.assertEqual(self.read()["playback"]["status"], "paused")
        self.wait(level=2)
        mesh.recv_alert.side_effect = [dict(node=42, level=2, distance_cm=60, kind=1, seq=1)] + [None] * 100
        self.wait(remote_level=2)
        self.command("step")
        self.wait(level=3)
        self.command("stop")
        self.command("reset")
        self.wait(remote_level=2, level=0, distance_cm=300)
        for link in (mesh, zigbee, mesh.peer):
            link.disconnect.assert_not_called()
            link.send_alert.assert_not_called()
            link.transmit_test.assert_not_called()
            link.transport.inject_rx.assert_not_called()


@override_settings(ALLOWED_HOSTS=["testserver"])
class ExperienceTests(SimpleTestCase):
    def test_live_navigation_and_page_budget(self):
        from pathlib import Path
        from web.playback import SCENES
        from tests.test_ui import MAX_FRONTEND_BYTES
        self.assertContains(self.client.get("/"), 'href="/live/"')
        page = self.client.get("/live/")
        self.assertContains(page, 'aria-current="page"', count=1)
        self.assertContains(page, "Live Experience")
        for scene in SCENES:
            self.assertContains(page, scene)
        self.assertNotContains(page, "<script>")
        self.assertNotContains(page, "<style>")
        static = Path(__file__).resolve().parents[1] / "web" / "static"
        paths = re.findall(r'(?:src|href)="/static/((?:web|live)/[^"]+)"', page.content.decode())
        self.assertIn("live/experience.js", paths)
        self.assertLess(len(page.content) + sum((static / p).stat().st_size for p in paths), MAX_FRONTEND_BYTES)
