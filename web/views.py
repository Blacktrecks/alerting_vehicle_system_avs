"""Thin Django views: parse the request, call ``web.api``, return JSON or a page. No hardware access here."""

import json

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from . import api
from .auth import require_token
from sim import devices, radio_lab, supervision
from .auth import configured
from app import node

from . import exports as exporter

node.on_shutdown(radio_lab.clear)
node.on_shutdown(supervision.close)

NAV_ITEMS = [
    {"key": "dashboard", "label": "Driver Mode", "url": "/", "icon": "dashboard"},
    {"key": "overview", "label": "Overview", "url": "/overview/", "icon": "dashboard"},
    {"key": "radio", "label": "Radio Lab", "url": "/radio/", "icon": "radio"},
    {"key": "hardware", "label": "Hardware Lab", "url": "/hardware/", "icon": "hardware"},
    {"key": "simulation", "label": "Simulation", "url": "/simulation/", "icon": "flask"},
    {"key": "logs", "label": "Diagnostics", "url": "/logs/", "icon": "logs"},
    {"key": "tests", "label": "Validation", "url": "/tests/", "icon": "check"},
    {"key": "system", "label": "Settings", "url": "/system/", "icon": "system"},
]


def _page_context(request, page_key, **extra):
    """Add nav and active page to the context."""
    ctx = {"nav": NAV_ITEMS, "active": page_key, "page": page_key}
    ctx.update(extra)
    return ctx


def _params(request):
    """Request parameters from a JSON body or a form post."""
    if request.content_type == "application/json":
        try:
            data = json.loads(request.body or b"{}")
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}
    return request.POST.dict()


def _json(result):
    status, payload = result
    return JsonResponse(payload, status=status)


# ----------------------------------------------------------------------------- pages
@require_GET
def page_dashboard(request):
    return render(request, "web/dashboard.html", _page_context(request, "dashboard"))


@require_GET
def page_overview(request):
    return render(request, "web/overview.html", _page_context(request, "overview"))


@require_GET
def page_devices(request):
    return render(request, "web/devices.html", _page_context(request, "radio"))


@require_GET
def page_simulation(request):
    return render(request, "web/simulation.html", _page_context(request, "simulation"))


@require_GET
def page_tests(request):
    return render(request, "web/tests.html", _page_context(request, "tests"))


@require_GET
def page_radio(request):
    return render(request, "web/radio.html", _page_context(request, "radio", subtab=request.GET.get("sub", "messages")))


@require_GET
def page_hardware(request):
    legacy = {"sim-inputs": page_simulation, "test-report": page_tests}
    if request.GET.get("sub") in legacy:
        return legacy[request.GET["sub"]](request)
    return render(request, "web/hardware.html", _page_context(request, "hardware"))


@require_GET
def page_logs(request):
    return render(request, "web/logs.html", _page_context(request, "logs"))


@require_GET
def page_system(request):
    return render(request, "web/system_page.html", _page_context(request, "system"))


# ------------------------------------------------------------------------------ API
@require_GET
def api_state(request):
    return _json((200, api.state()))


@require_GET
def api_system(request):
    """GET /api/system/ (D6): versions, GPIO chip, serial by-id, pins, step stats, redacted env."""
    from . import system as sysinfo
    return _json((200, sysinfo.system()))


@require_GET
def api_logs(request):
    """GET /api/logs/ (D7): filtered log query."""
    return _json(exporter.logs_query(request.GET.dict()))


@require_GET
def api_packets(request):
    """GET /api/packets/ (D7): filtered packet query."""
    return _json(exporter.packets_query(request.GET.dict()))


@require_GET
def api_sensor_history(request):
    """GET /api/sensors/history/ (D7): the last N seconds of samples."""
    return _json(exporter.sensor_history(request.GET.dict()))


@require_GET
def api_export(request, kind):
    """GET /api/export/<kind>/ (D7): logs.txt, logs.jsonl, packets.csv, sensors.csv, tests.json,
    bundle.zip. Each export carries the time/mode/commit header and no secret value."""
    status, payload = exporter.export(kind, request.GET.dict())
    if status != 200:
        return _json((status, payload))
    response = HttpResponse(payload["body"], content_type=payload["content_type"])
    response["Content-Disposition"] = 'attachment; filename="%s"' % payload["filename"]
    return response


@require_POST
def api_pulse(request, output):
    return _json(api.pulse(output, _params(request).get("duration_ms")))


@require_POST
def api_outputs_off(request):
    return _json(api.outputs_off())


@require_POST
def api_distance_read(request):
    return _json(api.distance_read())


@require_POST
def api_mesh_test(request):
    return _json(api.mesh_test(_params(request).get("text", api.MESH_TEST_TEXT)))


@require_POST
def api_sim_reset(request):
    return _json(api.sim_reset())


@require_POST
def api_sim_distance(request):
    return _json(api.sim_distance(_params(request).get("distance_cm")))


@require_POST
def api_sim_vibration(request):
    return _json(api.sim_vibration(_params(request).get("count")))


@require_POST
def api_sim_remote_alert(request):
    p = _params(request)
    return _json(api.sim_remote_alert(p.get("vehicle", ""), p.get("script", ""), p.get("radio", "mesh")))


@require_GET
def api_tests_list(request):
    return _json(api.tests_list())


@require_POST
def api_tests_run(request):
    return _json(api.tests_run(str(_params(request).get("name", "all"))))


@require_GET
def api_demo_status(request):
    return _json(api.demo_status())


@require_POST
def api_demo_start(request):
    return _json(api.demo_start())


@require_POST
def api_demo_stop(request):
    return _json(api.demo_stop())


@require_GET
def api_devices(request):
    return _json(api.devices_state())


@require_POST
def api_devices_scan(request):
    return _json(api.devices_scan())


@require_POST
def api_devices_add(request):
    p = _params(request)
    return _json(api.devices_add_tcp(p.get("host", ""), p.get("port")))


@require_POST
def api_device_action(request, device_id, action):
    return _json(api.device_action(device_id, action, api.parse_confirm(_params(request).get("confirm"))))


def api_mode(request):
    """GET /api/mode/ and POST /api/mode/ with {mode, confirm: true} (D4)."""
    if request.method == "POST":
        p = _params(request)
        return _json(api.set_mode(p.get("mode", ""), api.parse_confirm(p.get("confirm"))))
    return _json(api.mode_state())


@require_POST
def api_access(request):
    from .auth import configured
    return JsonResponse({"protected": bool(configured())})


@api.owned
def _pair_request(params):
    if params is not None:
        return radio_lab.run(params, devices.bench_links() if params.get("mode") == "RF" else (),
                             sample=api.state() if params.get("hybrid") is True else None)
    links = list(devices.radio_info().values())
    links.extend(d.get("link") or {} for d in devices.list_devices())
    return 200, radio_lab.inventory(links, devices.bench_links())


def api_radio_lab(request):
    if request.method == "GET":
        return _json(_pair_request(None))
    return _radio_test(request)


@require_POST
@require_token
def _radio_test(request):
    params = _params(request)
    if "ticket" in params or params.get("hybrid") is True or "action" in params:
        if not configured() or request.META.get("REMOTE_ADDR") not in ("127.0.0.1", "::1"):
            return JsonResponse({"error": "Local dashboard authentication required"}, status=403)
        if "action" in params:
            return _json(_control(params))
    return _json(_pair_request(params))


@api.owned
def _control(params):
    return supervision.control(params, devices.bench_links())
