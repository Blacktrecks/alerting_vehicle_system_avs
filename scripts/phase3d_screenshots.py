"""Firefox on an isolated SIMULATED worker. Use --live for Phase 3E checks without writing images."""
import base64
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from wsgiref.simple_server import make_server, WSGIRequestHandler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/screenshots/phase3d1"
sys.path.insert(0, str(ROOT))
os.environ.update(DJANGO_SETTINGS_MODULE="config.settings", DJANGO_DEBUG="1", NODE_AUTOSTART="0",
                  MCD_SIMULATE="1", MCD_GPIO_ENABLED="0", MCD_HW_TESTS="0", MCD_RADIO_SIMULATE="1", AVS_IMPACT_MIN_EDGES="3")
for key in ("SIM_V2_PORT", "SIM_V2_HOST", "SIM_V3_PORT", "SIM_V3_HOST"):
    os.environ.pop(key, None)

from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.wsgi import get_wsgi_application

app = StaticFilesHandler(get_wsgi_application())
from app import node
from web import api

offline = threading.Event()
posts = []


def serve(env, start):
    if offline.is_set() and env["PATH_INFO"].startswith("/api/"):
        start("503 Unavailable", [("Content-Type", "application/json")])
        return [b"{}"]
    def record(status, headers, exc_info=None):
        if env["REQUEST_METHOD"] == "POST":
            posts.append((env["PATH_INFO"], int(status[:3])))
            print(posts[-1], flush=True)
        return start(status, headers, exc_info)
    return app(env, record)


class Quiet(WSGIRequestHandler):
    def log_message(self, fmt, *args):
        pass


def exercise(sock, origin):
    stream = sock.makefile("rb")

    def read():
        size = b""
        while (c := stream.read(1)) != b":":
            if not c:
                raise EOFError
            size += c
        return json.loads(stream.read(int(size)))

    read()

    def call(method, **params):
        msg = json.dumps([0, 1, "WebDriver:" + method, params]).encode()
        sock.sendall(str(len(msg)).encode() + b":" + msg)
        _, _, err, data = read()
        if err:
            raise RuntimeError(err["message"])
        return data

    def js(script):
        return call("ExecuteScript", script=script, args=[], newSandbox=True)["value"]

    def wait(expr, seconds=6):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if js("return " + expr):
                return
            time.sleep(.08)
        raise RuntimeError(expr, js("return document.body.innerText.slice(0,600)"))

    mobile = None

    def size(w, h):
        nonlocal mobile
        if mobile:
            call("SwitchToFrame", id=None)
            js("document.querySelector('iframe').remove()")
            mobile = None
        if w == 390:
            size(800, 900)
            # Firefox enforces a minimum outer width. Capture the actual child viewport.
            frame = js("""
                const f = document.createElement('iframe');
                f.style.cssText = 'position:fixed;inset:0;border:0;width:390px;height:844px;z-index:99';
                f.src = window.location.href;
                document.body.append(f);
                return f;
            """)
            mobile = next(iter(frame.values()))
            time.sleep(.65)
            call("SwitchToFrame", id=0)
            wait("document.getElementById('heartbeat')?.textContent === 'Running'")
            assert js("return [window.innerWidth,window.innerHeight]") == [w,h]
            return w,h
        call("SetWindowRect", width=w, height=h)
        dw, dh = js("return [window.outerWidth-window.innerWidth,window.outerHeight-window.innerHeight]")
        call("SetWindowRect", width=w+dw, height=h+dh)
        time.sleep(.2)
        actual = js("return [window.innerWidth,window.innerHeight]")
        if actual != [w, h]:
            raise RuntimeError(actual)
        return w, h

    def visit(path):
        call("Navigate", url=origin + path)
        wait("document.getElementById('heartbeat').textContent !== 'Connecting…'")
        time.sleep(.4)

    def click(selector):
        wait(f'document.querySelector("{selector}")?.matches(":enabled")')
        js(f'document.querySelector("{selector}").click()')

    def check(view, name=None):
        dims = js("return [document.documentElement.scrollWidth,document.documentElement.scrollHeight]")
        print(name or js("return window.location.pathname"), view, dims, flush=True)
        assert dims[0] <= view[0]
        if js("return window.location.pathname === '/'"):
            assert dims[1] <= view[1]
        if name:
            if mobile:
                call("SwitchToFrame", id=None)
                shot = call("TakeScreenshot", id=mobile, full=False)
                call("SwitchToFrame", id=0)
            else:
                shot = call("TakeScreenshot", full=False)
            data = base64.b64decode(shot["value"])
            assert struct.unpack(">II", data[16:24]) == view
            (OUT / f"{name}-{view[0]}x{view[1]}.png").write_bytes(data)

    def driver(word, name=None):
        wait(f'document.getElementById("banner-word").textContent === "{word}"')
        time.sleep(.32)
        check(pi, "driver-" + name if name else None)

    def select(control, value):
        sent = len(posts)
        js(f"""const field = document.getElementById('{control}');
               field.value = {json.dumps(value)};
               field.dispatchEvent(new Event('change'));""")

        if control == "speed":
            end = time.monotonic() + 3
            while len(posts) == sent and time.monotonic() < end:
                time.sleep(.05)
            assert posts[sent:] == [("/api/live/", 200)]
            time.sleep(.1)

    def studio_scenarios():
        # Phase 3E added a guided option and moved progression off the page.
        visit("/simulation/")
        select("speed", "4")
        wait("document.getElementById('speed').value==='4' && !document.getElementById('scene').disabled")
        for scene, count, expected in (
            ("Normal driving", 1, "CLEAR"), ("Approach obstacle", 4, "DANGER"),
            ("Critical proximity", 1, "DANGER"), ("Collision", 1, "IMPACT"),
            ("Remote hazard", 1, "Remote L3"), ("Hazard cleared", 2, "Remote L0"),
            ("Radio loss", 1, "V2 · Offline"), ("Radio recovery", 2, "V2 · Available"),
            ("Sensor unavailable", 1, "NO TARGET"), ("Multiple alerts", 2, "Remote L3"),
        ):
            select("scene", scene)
            click("#play")
            wait(f"document.getElementById('stage').textContent.startsWith('COMPLETE · {count}/{count}')"
                 f" && document.getElementById('expected').textContent.endsWith('{scene}')", 12)
            target = "road" if scene.startswith("Radio") else "actual"
            wait(f"document.getElementById('{target}').textContent.includes('{expected}')")
            print(scene, expected, flush=True)

    def live_experience():
        visit("/live/")
        check(pi)
        wait("document.getElementById('gap').textContent==='300 cm'")
        assert js("return matchMedia('(prefers-reduced-motion: reduce)').matches")
        initial = js("return document.getElementById('barrier').style.transform")
        select("distance-input", "60")
        wait("document.getElementById('local').textContent==='WARNING'")
        assert api.state()["distance_cm"] == 60
        assert js("return document.getElementById('barrier').style.transform") != initial
        assert js("return getComputedStyle(document.getElementById('car-A')).transitionDuration") == "0s"
        click("#play")
        wait("document.getElementById('stage').textContent.startsWith('PLAYING')")
        click("#pause")
        wait("document.getElementById('stage').textContent.startsWith('PAUSED')")
        paused = js("return document.getElementById('stage').textContent")
        visit("/live/")
        assert js("return document.getElementById('stage').textContent") == paused
        visit("/simulation/")
        click("#step")
        wait("document.getElementById('progress').value===2")
        visit("/live/")
        wait("document.getElementById('gap').textContent==='225 cm'")
        click("#resume")
        wait("document.getElementById('stage').textContent.startsWith('PLAYING')")
        click("#stop")
        wait("document.getElementById('stage').textContent.startsWith('STOPPED')")
        click("#restart")
        wait("document.getElementById('stage').textContent.startsWith('IDLE')")
        select("speed", "2")
        wait("document.getElementById('speed').value==='2'")
        click("#play")
        for index, word in enumerate(("CLEAR", "CLEAR", "CAUTION", "WARNING", "DANGER", "IMPACT",
                                      None, None, None, None, None, "CLEAR"), 1):
            wait(f"document.getElementById('progress').value==={index}", 8)
            if word:
                wait(f"document.getElementById('local').textContent==='{word}'")
            if index == 8:
                wait("document.getElementById('packet').textContent.includes('PENDING RECEPTION')")
            if index == 9:
                click("#selector button[data-pick=B]")
                wait("document.getElementById('packet').textContent.includes('SIGNATURE VERIFIED')"
                     " && document.getElementById('severity').textContent.includes('IMPACT')")
            if index == 10:
                click("#pause")
                wait("document.getElementById('stage').textContent.startsWith('PAUSED')")
                wait("document.getElementById('severity').textContent==='HAZARD EXPIRED'", 15)
                click("#resume")
            if index == 11:
                wait("document.getElementById('severity').textContent==='HAZARD CLEARED'")
            print("Guided", index, js("return document.getElementById('expected').textContent"), flush=True)
        wait("document.getElementById('stage').textContent.startsWith('COMPLETE')")
        assert api.state()["distance_cm"] == 300
        assert js("return document.getElementById('packet').getBoundingClientRect().bottom<=innerHeight")
        check(size(1280, 800))
        check(size(390, 844))
        size(1920, 1080)
        click("#present")
        wait("document.body.classList.contains('presenting')")
        check((1920, 1080))
        click("#present")
        wait("!document.body.classList.contains('presenting')")
        studio_scenarios()

    def inspect_page(page):
        view = size(1280,800)
        visit("/"+page+"/")
        if page == "network":
            wait("document.getElementById('chooseA')")
            for k in ("A","B","V2","V3"):
                click("#choose"+k)
                js("document.getElementById('position').value='SIMULATED'")
                click("#save")
                time.sleep(.6)
            wait("document.querySelectorAll('.marker').length===4")
            js("document.querySelector('.marker').click()")
            wait("document.getElementById('chooseA').getAttribute('aria-pressed')==='true'")
            click("#reset-view")
            click("#fit")
            check(view,"map")
            size(*pi)
            click("#fit")
            wait("document.getElementById('map').getBoundingClientRect().bottom<=innerHeight")
            check(pi,"map")
            from sim import radio_lab
            trial = dict(mode="SIMULATED", source="A", dest="B", kind="WARNING")
            assert node.execute(radio_lab.run, trial)[0] == 200
            wait("document.querySelector('.delivery') && document.getElementById('traffic').textContent.includes('SIMULATED')")
            check(pi,"delivery")
            wait("!document.querySelector('.delivery')")
            size(*view)
            if os.environ.get("AVS_CHECK_OSM") == "1":
                click("#tiles")
                wait("!document.getElementById('map-info').textContent.startsWith('Loading')", 16)
                print(js("return document.getElementById('map-info').textContent"), flush=True)
                tiles = js("""return [...document.querySelectorAll('img.leaflet-tile')]
                            .map(i=>[i.naturalWidth,i.referrerPolicy])""")
                print("Browser tile evidence", tiles, flush=True)
                assert tiles, "Online rendering unavailable"
                assert all(t == [256, "strict-origin"] for t in tiles)
                check(view,"online")
                js("document.querySelector('img.leaflet-tile').dispatchEvent(new Event('error'))")
                wait("document.getElementById('map-info').textContent.includes('Tiles unavailable')"
                     " && !document.querySelector('img.leaflet-tile')")
                assert js("return document.querySelectorAll('.marker').length") == 4
            click("#scheme")
        if page == "simulation":
            select("scene", "Normal driving")
            click("#play")
            wait("document.getElementById('progress').value===1")
        if page == "radio":
            js("document.querySelector('#supervision details').open=true")
            assert js("return document.getElementById('open-rf').disabled")
            assert js("""return [...document.querySelectorAll('.observations input')]
                         .filter(i=>i.required && !i.value).length===4""")
            check(view, "authorization")
            js("document.querySelector('#supervision details').open=false")
            js("const t=document.getElementById('pair-text'); t.value='Bench check'; t.dispatchEvent(new Event('input'))")
            click("#pair-send")
            wait("document.getElementById('pair-result').textContent.includes('SIMULATED')")
        check(view,page)
        for dims in [(390,844),(800,480),(1920,1080)]:
            check(size(*dims),page+"-pi" if dims[0]==800 and page in ("network","simulation") else None)

    print(call("NewSession", capabilities={"alwaysMatch": {}})["capabilities"]["browserVersion"])
    pi = size(800, 480)
    if "--live" in sys.argv:
        live_experience()
        assert posts and all(200 <= status < 300 for _, status in posts)
        call("DeleteSession")
        return
    if "--network" in sys.argv:
        for page in ("radio","network"):
            inspect_page(page)
        call("DeleteSession")
        return
    offline.set()
    visit("/")
    driver("CONNECTION LOST")
    offline.clear()
    wait("document.getElementById('heartbeat').textContent==='Running'")
    driver("CLEAR", "clear")
    for cm, level in [(120, "CAUTION"), (80, "WARNING"), (30, "DANGER")]:
        assert api.sim_distance(cm)[0] == 200
        driver(level, level.lower())
        assert js("return document.querySelector('.obstacle').style.transform")
    check(size(390, 844), "driver-mobile")
    check(size(1920, 1080))
    size(*pi)
    assert api.sim_vibration(6)[0] == 200
    driver("IMPACT", "impact")
    assert api.sim_distance(0)[0] == 200
    driver("NO DATA", "no-data")
    assert js("return getComputedStyle(document.querySelector('.obstacle')).display==='none'")
    assert api.sim_distance(300)[0] == 200
    driver("CLEAR")
    assert api.sim_remote_alert("V2","danger")[0] == 200
    wait("document.getElementById('hazard-level').textContent==='DANGER'")
    check(pi, "driver-remote")
    check(size(1280,800))
    check(size(1920,1080),"desktop")
    for page in ("radio","overview","network","simulation","hardware","events","logs","tests","system"):
        inspect_page(page)
    size(1280,800)
    studio_scenarios()
    assert all(200 <= status < 300 for _,status in posts)
    call("DeleteSession")
if __name__ == "__main__":
    if "--live" not in sys.argv:
        OUT.mkdir(exist_ok=True, parents=True)
    host = "127.0.0.1"
    with tempfile.TemporaryDirectory() as profile, make_server(host, 0, serve, handler_class=Quiet) as server:
        with socket.socket() as reserve:
            reserve.bind((host, 0))
            port = reserve.getsockname()[1]
        Path(profile, "user.js").write_text(f'user_pref("marionette.port", {port});\n')
        if "--live" in sys.argv:
            with Path(profile, "user.js").open("a") as preferences:
                preferences.write('user_pref("ui.prefersReducedMotion", 1);\n')
        node.NODE_vStart()
        threading.Thread(target=server.serve_forever, daemon=True).start()
        firefox = subprocess.Popen(["firefox", "--headless", "--no-remote", "--profile", profile,
                                    "--marionette", "about:blank"], stdout=subprocess.DEVNULL)
        try:
            for _ in range(80):
                try:
                    connection = socket.create_connection((host, port), timeout=15)
                    break
                except OSError:
                    time.sleep(.25)
            else:
                raise RuntimeError("Firefox unavailable")
            with connection:
                exercise(connection, f"http://{host}:{server.server_port}")
        finally:
            firefox.terminate()
            firefox.wait(timeout=10)
            server.shutdown()
            node.NODE_vStop()
