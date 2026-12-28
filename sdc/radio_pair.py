"""Two independent USB sessions. Inventory and host bridging never send on air."""
import argparse
import json
import logging
import os
import time
import uuid
from contextlib import ExitStack
from datetime import datetime, timezone

from mcd import config
from .meshtastic_link import MeshtasticLink
from .packets import encode_alert, decode_alert


def enum_name(obj, key):
    if obj is None:
        return None
    field = obj.DESCRIPTOR.fields_by_name.get(key)
    if field and field.enum_type:
        value = field.enum_type.values_by_number.get(getattr(obj, key))
        return value.name if value else None


def metadata(iface):
    """Allowlist individual fields. Never serialize a channel or user object."""
    user = (iface.getMyNodeInfo() or {}).get("user") or {}
    local = iface.localNode
    lora = getattr(local.localConfig, "lora", None)
    channels = [{"index": c.index, "role": enum_name(c, "role"), "name": c.settings.name}
                for c in local.channels or [] if c.role]
    return {"node": user.get("id"), "short": user.get("shortName"), "long": user.get("longName"),
            "model": user.get("hwModel"), "firmware": getattr(iface.metadata, "firmware_version", None),
            "region": enum_name(lora, "region"), "preset": enum_name(lora, "modem_preset"),
            "slot": getattr(lora, "channel_num", None),
            "offset": getattr(lora, "frequency_offset", None),
            "frequency": getattr(lora, "override_frequency", None),
            "duty_override": getattr(lora, "override_duty_cycle", None),
            "use_preset": getattr(lora, "use_preset", None), "channels": channels,
            "peer_count_cached": len(set(iface.nodes or {}) - {user.get("id")})}


def host_bridge(source, target):
    """Transfer the USB-reported identity to the other session's host-side inbox only."""
    a, b = source.info(), target.info()
    if not a.get("device", {}).get("node") or not b.get("device", {}).get("node"):
        return {"status": "BLOCKED"}
    if a["device"]["node"] == b["device"]["node"]:
        return {"status": "BLOCKED"}
    record = {"source": a["device"]["node"], "target": b["device"]["node"],
              "id": uuid.uuid4().hex, "status": "HOST ONLY", "radio_rx": False}
    target.host_inbox.append(record)
    return record


def compatibility(a, b, verified_region=None):
    if not a or not b:
        return "UNKNOWN"
    for key in ("region", "preset", "channels"):
        if not a.get(key) or not b.get(key) or "UNSET" in (a[key], b[key]):
            return "UNKNOWN"
        if a[key] != b[key]:
            return "INCOMPATIBLE"
    for key in ("slot", "offset", "frequency", "duty_override"):
        if a.get(key) != b.get(key):
            return "INCOMPATIBLE"
    if verified_region == a["region"] and a["use_preset"] and b["use_preset"]:
        return "OPERATOR VERIFIED"
    return "UNKNOWN"


def rf_test(source, target, region, text=None, timeout=30):
    """One direct transmission after operator verification of bands, region and channel."""
    a, b = (link.info().get("device") for link in (source, target))
    if (compatibility(a, b, region) != "OPERATOR VERIFIED" or not a["node"] or not b["node"]
            or a["node"] == b["node"] or source.simulated or target.simulated):
        return {"status": "BLOCKED"}
    token = uuid.uuid4().hex
    if text is None:
        payload = encode_alert(int(token[:2], 16), 1, 0, 300, int(a["node"][1:], 16))
    else:
        payload = (token + " " + text).encode()
    if len(payload) > 200:
        return {"status": "BLOCKED"}
    target.poll()
    requested = datetime.now(timezone.utc).isoformat()
    start = time.monotonic()
    sent, packet_id = source.transmit_test(b["node"], payload, text is not None)
    result = {"source": a["node"], "dest": b["node"], "id": packet_id, "bytes": sent,
              "status": "FAIL", "peer_rx": False, "test_id": token, "requested": requested,
              "payload": payload.hex(), "signature": None, "reason": "FAILED"}
    if not sent or not packet_id:
        return result
    result["reason"] = "TIMEOUT"
    while time.monotonic() - start < timeout:
        for event in target.poll():
            if (event.get("from") == a["node"] and event["id"] == packet_id
                    and event["payload"] == payload.hex() and event["to"] == b["node"]
                    and event["portnum"] == (1 if text is not None else 256)
                    and not event["via_mqtt"] and event["monotonic"] >= start):
                result.update(status="PASS", reason=None, peer_rx=True, received=event["ts"],
                              latency_ms=round((event["monotonic"] - start) * 1000, 1),
                              rssi=event["rssi"], snr=event["snr"])
                if text is None:
                    result["alert"] = decode_alert(bytes.fromhex(event["payload"]))
                    result["signature"] = "VALID"
                else:
                    result["text"] = bytes.fromhex(event["payload"]).decode()
                return result
        time.sleep(0.1)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ports", nargs=2)
    parser.add_argument("--verified-region", help="attest physical bands, local permission and matching channel keys")
    parser.add_argument("--direction", choices=["AB", "BA", "both"])
    parser.add_argument("--text", help="omit for signed clear alert")
    args = parser.parse_args()
    if config.forces_simulation() or os.path.samefile(*args.ports):
        parser.error("two distinct physical ports and non-simulation mode required")
    logging.disable(logging.CRITICAL)
    with ExitStack() as stack:
        links = []
        for name, port in zip("AB", args.ports):
            link = MeshtasticLink(name=name, port=port, simulated=False)
            stack.callback(link.disconnect)
            link.connect(timeout=14)
            links.append(link)
            info = link.info()
            print(json.dumps({k: info.get(k) for k in ("name", "port", "connected", "error", "device", "last_contact")}), flush=True)
        a, b = links
        print("Compatibility", compatibility(a.info().get("device"), b.info().get("device"), args.verified_region))
        print("USB bridge", host_bridge(a, b), host_bridge(b, a))
        if args.direction and args.verified_region:
            for index, direction in enumerate(["AB", "BA"] if args.direction == "both" else [args.direction]):
                if index:
                    time.sleep(60)
                src, dst = (a, b) if direction == "AB" else (b, a)
                print(json.dumps(rf_test(src, dst, args.verified_region, args.text)), flush=True)


if __name__ == "__main__":
    main()
