"""LoRa Meshtastic link: stock Meshtastic firmware reached over USB serial or TCP (port 4403).

Backend selection (``MCD_SIMULATE``, same rule as the other drivers):

* ``1``    -> simulated transport
* ``0``    -> real device (connect() returns False with an error message if it is missing)
* ``auto`` -> real only if the device exists (serial path present, or a TCP host was given)

Several instances can exist at the same time (the modem plus the extra boards used as simulated
remote vehicles); each has its own name, queue and sequence counter.

Receiving never blocks: the meshtastic library calls back from its own thread and the callback
only puts an event into a queue that ``poll()`` drains.

Alerts are the signed 14-byte packet sent as raw bytes on the PRIVATE_APP port (256).
"""

from __future__ import annotations

import logging
from collections import deque
import os
import queue
import threading
import time
from mcd import ownership
from typing import Any

from mcd import config

from .alert_link import AlertLinkMixin
from .packets import node_id_from_name
from . import pair_monitor
from .transport_sim import SimulatedTransport

log = logging.getLogger(__name__)

ALERT_PORTNUM = 256          # PRIVATE_APP
TEXT_PORTNUM = 1             # TEXT_MESSAGE_APP
CONNECT_TIMEOUT = 1.0        # connect must not block the caller longer than this
_RX_QUEUE_MAX = 256


def _now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


class MeshtasticLink(AlertLinkMixin):
    def __init__(self, *, port: str | None = None, host: str | None = None, portnum: int = 4403,
                 name: str = "meshtastic", node_id: int | None = None,
                 simulated: bool | None = None, loopback: bool = False, modem: bool = False):
        """``modem=True`` selects the Pi's own radio port from MCD config when no port is given."""
        self.name = name
        self.host_inbox = deque(maxlen=32)
        self.host = host
        self.portnum = int(portnum)
        self._connection_lock = threading.RLock()
        self._worker = self._lease = self._last_contact = None
        self._attempts = self._retry_at = 0
        self._closing = self._connecting = False
        self._config_error: str | None = None
        self.port = port
        if not host and not port and modem:
            cfg = config.usb_config(config.USB_CH_MESHTASTIC)
            self.port = cfg["port"]
            self._config_error = config.serial_error(config.USB_CH_MESHTASTIC, cfg)
        if simulated is None:
            exists = bool(host) or (bool(self.port) and os.path.exists(self.port)) \
                or self._config_error is not None
            simulated = config.simulate_radios() or config.use_simulation(exists)
        self.simulated = bool(simulated)
        self._error: str | None = None
        self._iface = None
        self._rx: queue.Queue = queue.Queue(maxsize=_RX_QUEUE_MAX)
        self._subscribed = False
        self.transport = SimulatedTransport(name=name, loopback=loopback) if self.simulated else None
        self._init_alerts(node_id if node_id is not None else node_id_from_name(name))

    # -- connection ----------------------------------------------------------------------------
    def connect(self, timeout=None, *, background=False):
        if self.simulated:
            return self.transport.is_open() or bool(self.transport.open())
        limit = CONNECT_TIMEOUT if timeout is None else float(timeout)
        with self._connection_lock:
            if self._closing:
                return False
            if self._iface is not None:
                return self.is_connected()
            if self._config_error or not (self.port or self.host):
                self._error = self._config_error or "missing endpoint"
                return False
            if self._connecting or time.monotonic() < self._retry_at or self._attempts >= 3:
                return False
            self._attempts += 1
            self._connecting = True
            self._deadline = time.monotonic() + (14 if background else limit)
            self._cancelled = False
            worker = self._worker = threading.Thread(target=self._open, name="mesh-open", daemon=True)
            worker.start()
        if background:
            return False
        worker.join(limit)
        with self._connection_lock:
            if worker is self._worker and self._connecting:
                self._cancelled = True
                self._error = "connection timed out"
            return self._iface is not None

    def _open(self):
        lease = iface = None
        try:
            if not self.host:
                lease = ownership.acquire(self.port)
            iface = self._connect_blocking()
            with self._connection_lock:
                if time.monotonic() > self._deadline:
                    self._error = "connection timed out"
                    self._cancelled = True
                if not self._cancelled and iface is not None and iface.isConnected.is_set():
                    from pubsub import pub
                    pub.subscribe(self._on_receive, "meshtastic.receive")
                    self._subscribed = True
                    self._iface, self._lease = iface, lease
                    self._last_contact = _now()
                    self._error = None
                    self._attempts = 0
                    iface = lease = None
        except Exception as exc:
            self._error = type(exc).__name__
        finally:
            try:
                if iface is not None:
                    iface.close()
            finally:
                if lease:
                    lease.close()
                with self._connection_lock:
                    self._connecting = False
                    if self._attempts:
                        self._retry_at = time.monotonic() + 2 ** self._attempts

    def _connect_blocking(self):
        from meshtastic.serial_interface import SerialInterface
        from meshtastic.tcp_interface import TCPInterface
        if self.host:
            return TCPInterface(hostname=self.host, portNumber=self.portnum, timeout=10)
        iface = SerialInterface(devPath=self.port, connectNow=False, timeout=10)
        try:
            iface.connect()
            return iface
        except Exception:
            iface.close()
            raise

    def retry(self):
        if not self.simulated and not self.is_connected():
            if self._iface is not None:
                self.disconnect()
            self.connect(background=True)

    def state(self) -> str:
        if self.simulated:
            return self.transport.state()
        if self.is_connected():
            return "connected"
        return "connecting" if self._connecting else "disconnected"

    def disconnect(self) -> None:
        if self.simulated:
            self.transport.close()
            return
        with self._connection_lock:
            self._closing = self._cancelled = True
            worker = self._worker
        if worker:
            worker.join()
        with self._connection_lock:
            self._attempts = self._retry_at = 0
            self._close()
            self._closing = False

    def _close(self):
        iface, self._iface = self._iface, None
        if iface is not None:
            try:
                iface.close()
            except Exception:
                log.debug("error while closing the meshtastic interface", exc_info=True)
        if self._lease:
            self._lease.close()
            self._lease = None
        self._rx = queue.Queue(maxsize=_RX_QUEUE_MAX)
        if self._subscribed:
            try:
                from pubsub import pub  # type: ignore
                pub.unsubscribe(self._on_receive, "meshtastic.receive")
            except Exception:
                pass
            self._subscribed = False

    def is_connected(self) -> bool:
        if self.simulated:
            return bool(self.transport.is_open())
        iface = self._iface
        return iface is not None and bool(iface.isConnected.is_set())

    # -- receive (library thread -> queue) -------------------------------------------------------
    def _on_receive(self, packet, interface=None):  # pragma: no cover - needs the meshtastic lib
        if interface is None or interface is not self._iface:
            return
        try:
            decoded = packet.get("decoded") or {}
            portnum = decoded.get("portnum")
            payload = decoded.get("payload") or b""
            if portnum == "PRIVATE_APP":
                num = ALERT_PORTNUM
            elif portnum == "TEXT_MESSAGE_APP":
                num = TEXT_PORTNUM
            else:
                return
            event = {"kind": "rx", "source": self.name, "portnum": num,
                     "payload": bytes(payload).hex(), "from": packet.get("fromId"), "ts": _now()}
            if num == TEXT_PORTNUM:
                event["text"] = decoded.get("text", "")
            self._last_contact = event["ts"]
            event.update(id=packet.get("id"), to=packet.get("toId"), via_mqtt=packet.get("viaMqtt"),
                         rssi=packet.get("rxRssi"), snr=packet.get("rxSnr"), monotonic=time.monotonic())
            self._rx.put_nowait(event)
            local = getattr(getattr(interface, "myInfo", None), "my_node_num", None)
            if self._lease and isinstance(local, int):
                pair_monitor.observe(event, f"!{local:08x}", TEXT_PORTNUM)
        except queue.Full:
            log.warning("%s: RX queue full, packet dropped", self.name)
        except Exception:
            log.debug("bad meshtastic packet ignored", exc_info=True)

    def poll(self) -> list[dict[str, Any]]:
        if self.simulated:
            return list(self.transport.poll())
        events = []
        while True:
            try:
                events.append(self._rx.get_nowait())
            except queue.Empty:
                return events

    # -- send ------------------------------------------------------------------------------------
    def send_text(self, dest: str, text: str) -> int:
        if self.simulated:
            return int(self.transport.send_text(dest, text))
        self._error = "RF blocked: use a verified pair"
        return 0

    def send_packet(self, dest, payload, portnum=ALERT_PORTNUM):
        if self.simulated:
            return int(self.transport.send_packet(dest, payload, portnum=portnum))
        self._error = "RF blocked: use a verified pair"
        return 0

    def transmit_test(self, dest, raw, text):
        try:
            if text:
                packet = self._iface.sendText(raw.decode(), destinationId=dest, wantAck=False)
            else:
                packet = self._iface.sendData(raw, destinationId=dest, portNum=ALERT_PORTNUM, wantAck=False)
            return len(raw), packet.id
        except Exception as exc:
            self._error = type(exc).__name__
            return 0, None

    def info(self) -> dict[str, Any]:
        if self.simulated:
            info = self.transport.info()
        else:
            info = {"id": self.name, "name": self.name,
                    "state": self.state(),
                    "transport": "tcp" if self.host else "serial",
                    "connected": self.is_connected(), "error": self._error}
            if self.host:
                info["host"], info["port"] = self.host, self.portnum
            else:
                info["port"] = self.port
        info["last_contact"] = self._last_contact
        info["owned"] = self._lease is not None
        info["peer_status"] = "SIMULATED" if self.simulated else "UNKNOWN"
        info["usb_present"] = bool(self.port and os.path.exists(self.port))
        iface = self._iface
        if iface is not None:
            from .radio_pair import metadata
            info["device"] = metadata(iface)
        info["simulated"] = self.simulated
        info["role"] = "meshtastic"
        info["device_type"] = "meshtastic"
        info["node_id"] = self._node_id
        if not self.simulated and self._config_error and not info.get("error"):
            info["error"] = self._config_error
        info["stats"] = self.stats()
        return info

    # -- AlertLinkMixin hooks --------------------------------------------------------------------
    def _send_wire(self, payload: bytes) -> int:
        return self.send_packet("^all", payload, portnum=ALERT_PORTNUM)

    def _rx_frames(self, events: list[dict]) -> list[bytes]:
        frames = []
        for event in events:
            if event.get("portnum") != ALERT_PORTNUM:
                continue
            try:
                frames.append(bytes.fromhex(event.get("payload", "")))
            except ValueError:
                continue
        return frames
