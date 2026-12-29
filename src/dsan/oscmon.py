"""See every OSC message that reaches Confidence (needs ``pip install dsan[osc]``).

:class:`OscMonitorLog` keeps a rolling log of messages, and a summary per address
(last value, count, rate, who sent it). Anything can feed it — the TruCue,
Millumin and OSC-in listeners do — and :class:`OscMonitorReceiver` listens on a
port of its own and records whatever arrives, for OSC that isn't meant for
Confidence at all.

    >>> log = OscMonitorLog()
    >>> rx = OscMonitorReceiver(9100, log)
    >>> log.addresses()            # [AddressStat(address='/ch/1/fader', ...), ...]
    >>> rx.close()
"""
from __future__ import annotations

import socket
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Tuple

#: How far back the rate per address looks, in seconds.
RATE_WINDOW = 2.0


@dataclass
class Entry:
    seq: int
    t: float                 # time.time()
    source: str              # e.g. "Monitor 9100 · 192.168.1.20", "TruCue 9017"
    address: str
    args: tuple


@dataclass
class AddressStat:
    address: str
    source: str
    args: tuple
    count: int
    first: float
    last: float
    _recent: Deque[float] = field(default_factory=lambda: deque(maxlen=512), repr=False)

    def rate(self, now: Optional[float] = None) -> float:
        """Messages per second over the last :data:`RATE_WINDOW` seconds."""
        now = time.time() if now is None else now
        n = sum(1 for t in self._recent if now - t <= RATE_WINDOW)
        return n / RATE_WINDOW


def format_value(a) -> str:
    if isinstance(a, bool):
        return "true" if a else "false"
    if isinstance(a, float):
        return f"{a:.4g}" if abs(a) >= 1e5 or (a and abs(a) < 1e-3) else f"{a:.3f}".rstrip("0").rstrip(".") or "0"
    if isinstance(a, (bytes, bytearray)):
        return f"<blob {len(a)} bytes>"
    if isinstance(a, str):                   # always quoted: a string "12" isn't the number 12
        return f'"{a}"'
    if a is None:
        return "nil"
    if isinstance(a, (list, tuple)):
        return "[" + " ".join(format_value(x) for x in a) + "]"
    return str(a)


def display_args(args: tuple, index: Optional[int] = None) -> str:
    """Values for showing on screen (a label): text as it is, numbers tidied, values
    separated by spaces. ``index`` (1-based) picks one value; empty if there's none."""
    if index is not None:
        if not 1 <= index <= len(args):
            return ""
        args = (args[index - 1],)
    return " ".join(a if isinstance(a, str) else format_value(a) for a in args)


def format_args(args: tuple, limit: int = 300) -> str:
    text = " ".join(format_value(a) for a in args)
    return text if len(text) <= limit else text[: limit - 1] + "…"


class OscMonitorLog:
    """A thread-safe rolling log of OSC messages and a summary per address."""

    def __init__(self, keep: int = 5000, max_addresses: int = 2000):
        self._lock = threading.Lock()
        self._entries: Deque[Entry] = deque(maxlen=keep)
        self._stats: Dict[str, AddressStat] = {}
        self._max_addresses = max_addresses
        self._seq = 0
        self.total = 0

    def add(self, source: str, address: str, args=(), t: Optional[float] = None) -> None:
        t = time.time() if t is None else t
        args = tuple(args)
        with self._lock:
            self._seq += 1
            self.total += 1
            self._entries.append(Entry(self._seq, t, source, address, args))
            st = self._stats.get(address)
            if st is None:
                if len(self._stats) >= self._max_addresses:      # a flood of unique addresses
                    oldest = min(self._stats.values(), key=lambda s: s.last)
                    del self._stats[oldest.address]
                st = self._stats[address] = AddressStat(address, source, args, 0, t, t)
            st.source, st.args, st.last = source, args, t
            st.count += 1
            st._recent.append(t)

    def since(self, seq: int) -> List[Entry]:
        """Entries newer than ``seq`` (0 for everything still kept)."""
        with self._lock:
            if not self._entries or self._entries[-1].seq <= seq:
                return []
            return [e for e in self._entries if e.seq > seq]

    @property
    def seq(self) -> int:
        return self._seq

    def addresses(self) -> List[AddressStat]:
        with self._lock:
            return sorted(self._stats.values(), key=lambda s: s.address.lower())

    def get(self, address: str, default=None):
        """The latest values received at ``address`` (a tuple), or ``default``."""
        with self._lock:
            st = self._stats.get(address)
            return st.args if st is not None else default

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._stats.clear()
            self.total = 0


class OscMonitorReceiver:
    """Listen on a UDP port and record every OSC message (bundles unpacked) in a log."""

    def __init__(self, port: int, log: OscMonitorLog, host: str = "0.0.0.0", label: str = "Monitor"):
        try:
            from pythonosc.osc_packet import OscPacket
        except ImportError as e:  # pragma: no cover
            raise ImportError("The OSC monitor needs python-osc: pip install 'dsan[osc]'") from e
        self._OscPacket = OscPacket
        self.log = log
        self.label = label
        self.received = 0
        self.bad = 0                 # packets that weren't OSC
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.bind((host, port))
        self._sock.settimeout(0.25)
        self.host, self.port = self._sock.getsockname()[:2]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="dsan-osc-monitor", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                data, addr = self._sock.recvfrom(65536)
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                messages = [m.message for m in self._OscPacket(data).messages]
            except Exception:
                self.bad += 1
                continue
            source = f"{self.label} {self.port} · {addr[0]}"
            for msg in messages:
                self.received += 1
                self.log.add(source, msg.address, tuple(msg.params))

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=1.0)
        self._sock.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


__all__ = ["AddressStat", "Entry", "OscMonitorLog", "OscMonitorReceiver", "RATE_WINDOW",
           "display_args", "format_args", "format_value"]
