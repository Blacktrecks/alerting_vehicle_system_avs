"""Bounded observations of the bench pair. Never consume a link's operational queue."""
from collections import deque
from threading import Lock

from .packets import decode_alert, PacketError

IDS = {"A": "!62f9fd48", "B": "!43591484"}
LIMIT = 60
_rows = deque(maxlen=LIMIT)
_lock = Lock()


def record(**fields):
    row = dict(packet_id=None, test_id=None, signature=None, latency_ms=None, rssi=None, snr=None)
    row.update(fields)
    with _lock:
        _rows.appendleft(row)
    return row


def history():
    with _lock:
        return list(_rows)


def clear():
    with _lock:
        _rows.clear()


def observe(event, receiver, text_port):
    """Only direct messages addressed to this serial session. No acceptance or actuation."""
    src, dst = event.get("from"), event.get("to")
    if dst != receiver or src == dst or src not in IDS.values() or dst not in IDS.values():
        return
    signature = None
    if event["portnum"] == text_port:
        kind, payload = "TEXT", event["text"]
    else:
        kind = "PRIVATE"
        try:
            payload = decode_alert(bytes.fromhex(event["payload"]))
        except PacketError:
            payload, signature = None, "INVALID"
        else:
            kind, signature = "AVS", "VALID"
    record(source=src, dest=dst, timestamp=event["ts"], direction="RX", kind=kind,
           packet_id=event["id"], payload=payload, signature=signature,
           provenance="MQTT" if event["via_mqtt"] else "USB", outcome="UNVERIFIED",
           rssi=event["rssi"], snr=event["snr"])
