"""The on-screen clock must never wait for slow housekeeping on the GUI thread."""
import threading
import time

import pytest

from dsan.clock import ports as portsmod
from test_ltcontrol import make_window, pump, qapp  # noqa: F401  (fixtures)


def test_port_rescan_runs_off_the_gui_thread(qapp, make_window, monkeypatch):
    w = make_window()
    gui = threading.current_thread()
    seen = {}

    def slow_list(usb_only=False):
        seen["thread"] = threading.current_thread()
        time.sleep(0.4)                 # like a slow IOKit enumeration on some Macs
        return [portsmod.PortInfo("/dev/ttyUSB7", "FT232R USB UART", "A1", "1-1", 0x0403, 0x6001)]
    monkeypatch.setattr(portsmod, "list_ports", slow_list)
    w._detecting = False
    t0 = time.monotonic()
    w._scan_ports_in_background()
    assert time.monotonic() - t0 < 0.1          # returned at once: the GUI kept running
    assert pump(qapp, lambda: "/dev/ttyUSB7" in w._port_infos)
    assert seen["thread"] is not gui and not w._scan_busy


def test_overlapping_scans_are_skipped(qapp, make_window, monkeypatch):
    w = make_window()
    calls = []
    monkeypatch.setattr(portsmod, "list_ports", lambda usb_only=False: (calls.append(1), time.sleep(0.2), [])[2])
    w._scan_ports_in_background()
    w._scan_ports_in_background()                # still busy: no second scan
    assert pump(qapp, lambda: not w._scan_busy)
    assert len(calls) == 1


def test_gui_stalls_reach_the_debug_console(qapp, make_window):
    w = make_window()
    w.debug_tap.enabled = True
    w.debug_tap.drain()
    w._timed("slow job", lambda: time.sleep(0.06))
    w._wd_last = time.monotonic() - 0.5
    w._watchdog()
    kinds = [(k, o[1]) for _t, k, o in w.debug_tap.drain()]
    assert ("gui-stall", "slow job") in kinds
    assert any(k == "gui-stall" and "GUI thread busy" in what for k, what in kinds)


def test_new_time_is_painted_immediately(qapp, make_window, monkeypatch):
    from dsan.limitimer import LimitimerState, Program
    w = make_window()
    w.limitimer = object()               # as if a Limitimer is connected
    painted = []
    monkeypatch.setattr(w.preview, "update", lambda: painted.append(1))
    st = LimitimerState(programs=(Program(1, 1, 300, 60, 10),) + tuple(Program(i) for i in (2, 3, 4)))
    w._on_lt_state(st)
    w._on_lt_state(st.__class__(**{**st.__dict__, "sequence": 5}))   # same time, new sequence: no repaint
    assert len(painted) == 1
    w._on_lt_state(LimitimerState(programs=(Program(1, 1, 300, 60, 11),) + st.programs[1:]))
    assert len(painted) == 2
    w.limitimer = None
