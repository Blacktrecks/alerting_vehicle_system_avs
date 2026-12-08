"""Thin Django views: parse the request, call ``web.api``, return JSON or a page. No hardware access here."""

import json

from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from . import api
from . import exports as exporter

NAV_ITEMS = [
    {"key": "dashboard", "label": "Dashboard", "url": "/", "icon": "dashboard"},
    {"key": "radio", "label": "Radio", "url": "/radio/", "icon": "radio"},
    {"key": "hardware", "label": "Hardware", "url": "/hardware/", "icon": "hardware"},
    {"key": "logs", "label": "Logs", "url": "/logs/", "icon": "logs"},
    {"key": "system", "label": "System", "url": "/system/", "icon": "system"},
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
def page_devices(request):
    return render(request, "web/radio.html", _page_context(request, "radio", subtab="devices"))


@require_GET
def page_simulation(request):
    return render(request, "web/hardware.html", _page_context(request, "hardware", subtab="sim-inputs"))


@require_GET
def page_tests(request):
    return render(request, "web/hardware.html", _page_context(request, "hardware", subtab="test-report"))


@require_GET
def page_radio(request):
    return render(request, "web/radio.html", _page_context(request, "radio", subtab=request.GET.get("sub", "messages")))


@require_GET
def page_hardware(request):
    return render(request, "web/hardware.html", _page_context(request, "hardware", subtab=request.GET.get("sub", "bench")))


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
    return _json(api.mesh_test())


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


@require_GET
def api_thresholds(request):
    """GET /api/thresholds/ — current alert thresholds."""
    return _json(api.thresholds_get())


@require_POST
def api_thresholds_set(request):
    """POST /api/thresholds/ with {thresholds: [[30,3],...], hysteresis: 5}."""
    p = _params(request)
    thresholds = p.get("thresholds")
    hysteresis = p.get("hysteresis")
    if not isinstance(thresholds, list):
        return _json((400, {"error": "thresholds must be a list"}))
    return _json(api.thresholds_set(thresholds, hysteresis))


@require_GET
def api_alert_history(request):
    """GET /api/alerts/ — last N alerts from the event log (additive endpoint for Phase C)."""
    limit = int(_params(request).get("limit", 10))
    return _json(api.alert_history(limit))
