"""Two disposable SIMULATED peers. One locally authorized physical trial at a time."""
from contextlib import ExitStack
from time import monotonic
from uuid import uuid4

from sdc.meshtastic_link import MeshtasticLink, TEXT_PORTNUM
from sdc.pair_monitor import IDS, clear, history, record
from sdc.radio_pair import approved_trial, compatibility
from sdc import pair_monitor

LEVELS = {"CLEAR": 0, "CAUTION": 1, "WARNING": 2, "DANGER": 3, "IMPACT": 3}
MAX_BYTES = 200
TEST_DISTANCE_CM = 300
BLOCK = "RF BLOCKED · Verify board bands, antennas, Romanian operating limits and matching primary channels and keys."


def inventory(links, sessions=()):
    nodes = {}
    for link in links:
        device = link.get("device") or {}
        if link.get("transport") != "serial" or link.get("simulated") or not link.get("owned"):
            continue
        for label, identity in IDS.items():
            if device.get("node") == identity and link.get("connected"):
                nodes[label] = device
    approval = approved_trial(sessions)
    return dict(approval=approval, nodes=nodes, ids=IDS, compatibility=compatibility(nodes.get("A"), nodes.get("B")),
                block="One approved RF trial available." if approval else BLOCK, history=history())


def run(params, sessions=()):
    source, dest, mode, kind = (params.get(k) for k in ("source", "dest", "mode", "kind"))
    text = params.get("text", "")
    if (any(type(v) is not str for v in (source, dest, mode, kind, text))
            or source not in IDS or dest not in IDS or source == dest
            or mode not in ("RF", "SIMULATED") or kind not in (*LEVELS, "TEXT")):
        return 400, {"error": "Select two different nodes, a mode and a test type."}
    try:
        raw = text.encode()
    except UnicodeError:
        return 400, {"error": "Invalid UTF-8"}
    if kind == "TEXT" and (not text.strip() or len(raw) > MAX_BYTES):
        return 400, {"error": "Enter 1–200 bytes of text."}
    if mode == "RF":
        sender = approved_trial(sessions, (source, kind))
        if not sender:
            return 409, {"error": BLOCK, "outcome": "BLOCKED"}
        tx = pair_monitor.start(sender, source, dest, kind, text)
        return (202 if tx["outcome"] == "SUBMITTED" else 503), tx
    test_id = uuid4().hex
    common = dict(source=source, dest=dest, kind=kind, provenance="SIMULATED", test_id=test_id)
    with ExitStack() as stack:
        peers = []
        for label in (source, dest):
            link = MeshtasticLink(name="SIMULATED " + label, simulated=True,
                                  node_id=int(IDS[label][1:], 16))
            stack.callback(link.disconnect)
            link.connect()
            peers.append(link)
        tx, rx = peers
        start = monotonic()
        if kind == "TEXT":
            sent = tx.send_packet(dest, raw, TEXT_PORTNUM)
        else:
            sent = tx.send_alert(2 if kind == "IMPACT" else 1, LEVELS[kind], TEST_DISTANCE_CM)
        if not sent:
            return 503, record(**common, direction="TX", outcome="FAILED", timestamp=now(), payload=None)
        event, = tx.poll()
        record(**common, direction="TX", outcome="SENT", timestamp=event["ts"],
               payload=text if kind == "TEXT" else kind)
        rx.transport.inject_rx(bytes.fromhex(event["payload"]), event["portnum"])
        if kind == "TEXT":
            received = rx.poll()
            data = bytes.fromhex(received[0]["payload"]).decode() if received else None
        else:
            data = rx.recv_alert()
        if data is None:
            return 504, record(**common, direction="RESULT", outcome="TIMEOUT", timestamp=now(), payload=None)
        return 200, record(**common, direction="RX", timestamp=now(), outcome="SIMULATED",
                           latency_ms=round((monotonic() - start) * 1000, 3), payload=data,
                           signature=None if kind == "TEXT" else "VALID")


def now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()
