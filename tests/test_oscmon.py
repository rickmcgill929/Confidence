"""The OSC monitor: log, receiver, and window."""
import socket
import time

import pytest

pytest.importorskip("pythonosc")
from pythonosc.osc_bundle_builder import IMMEDIATELY, OscBundleBuilder
from pythonosc.osc_message_builder import OscMessageBuilder
from pythonosc.udp_client import SimpleUDPClient

from dsan.oscmon import OscMonitorLog, OscMonitorReceiver, format_args, format_value
from test_ltcontrol import make_window, pump, qapp  # noqa: F401  (fixtures)


def wait(cond, timeout=2.0):
    end = time.time() + timeout
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


def test_log_keeps_entries_and_a_summary_per_address():
    log = OscMonitorLog()
    log.add("A", "/ch/1/fader", (0.75,), t=100.0)
    log.add("A", "/cue/go", (), t=100.5)
    log.add("B", "/ch/1/fader", (0.5,), t=101.0)
    stats = {s.address: s for s in log.addresses()}
    assert list(stats) == ["/ch/1/fader", "/cue/go"]
    f = stats["/ch/1/fader"]
    assert (f.args, f.count, f.source, f.first, f.last) == ((0.5,), 2, "B", 100.0, 101.0)
    assert f.rate(now=101.0) == 1.0                       # 2 messages in the last 2 s
    assert f.rate(now=110.0) == 0.0
    assert [e.address for e in log.since(0)] == ["/ch/1/fader", "/cue/go", "/ch/1/fader"]
    assert log.since(log.seq) == []
    assert [e.address for e in log.since(2)] == ["/ch/1/fader"]
    log.clear()
    assert log.addresses() == [] and log.since(0) == [] and log.total == 0


def test_log_limits():
    log = OscMonitorLog(keep=10, max_addresses=5)
    for i in range(20):
        log.add("A", f"/a/{i}", (i,), t=float(i))
    assert len(log.since(0)) == 10
    assert [s.address for s in log.addresses()] == [f"/a/{i}" for i in (15, 16, 17, 18, 19)]
    assert log.total == 20


def test_value_formatting():
    assert format_value(True) == "true" and format_value(None) == "nil"
    assert format_value(0.5) == "0.5" and format_value(1.0) == "1" and format_value(0.0) == "0"
    assert format_value(1234567.0) == "1.235e+06"
    assert format_value("go") == '"go"' and format_value("12") == '"12"' and format_value("") == '""'
    assert format_value('{"clip":"A"}') == '"{"clip":"A"}"'     # as it arrived, easy to read
    assert format_value(b"\x00\x01") == "<blob 2 bytes>"
    assert format_args((1, 0.25, "x")) == '1 0.25 "x"'
    assert format_args(("y" * 400,)).endswith("…")


def test_receiver_records_messages_and_bundles():
    log = OscMonitorLog()
    with OscMonitorReceiver(0, log) as rx:
        c = SimpleUDPClient("127.0.0.1", rx.port)
        c.send_message("/ch/1/fader", 0.75)
        c.send_message("/label", "Walk in")
        b = OscBundleBuilder(IMMEDIATELY)
        for a in ("/b/1", "/b/2"):
            m = OscMessageBuilder(a)
            m.add_arg(1)
            b.add_content(m.build())
        c.send(b.build())
        socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"not osc", ("127.0.0.1", rx.port))
        assert wait(lambda: rx.received == 4 and rx.bad == 1)
    stats = {s.address: s for s in log.addresses()}
    assert set(stats) == {"/ch/1/fader", "/label", "/b/1", "/b/2"}
    assert stats["/label"].args == ("Walk in",)
    assert stats["/b/1"].source == f"Monitor {rx.port} · 127.0.0.1"


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def test_monitor_window_shows_messages(qapp, make_window):
    w = make_window()
    w.show_osc_monitor()
    win = w.oscmon_window
    try:
        port = free_port()
        win.port.setValue(port)
        win.listen_box.setChecked(True)
        assert w.oscmon_rx is not None and w.oscmon_rx.port == port and not win.port.isEnabled()
        assert f"monitor port {port}" in w._oscmon_status()
        c = SimpleUDPClient("127.0.0.1", port)
        c.send_message("/mixer/ch/3/mute", 1)
        c.send_message("/lights/cue", "12.5 go")
        assert pump(qapp, lambda: win.table.rowCount() == 2, timeout=3)
        assert [win.table.item(r, 0).text() for r in range(2)] == ["/lights/cue", "/mixer/ch/3/mute"]
        assert win.table.item(0, 1).text() == '"12.5 go"'
        assert "/mixer/ch/3/mute  1" in win.text.toPlainText()

        win.filter.setText("mixer")                          # filter the table and the log
        win._refresh()
        assert win.table.rowCount() == 1 and "/lights/cue" not in win.text.toPlainText()
        win.filter.setText("")

        win.pause.setChecked(True)                           # paused: recorded but not shown
        c.send_message("/later", 2)
        assert wait(lambda: any(s.address == "/later" for s in w.osc_log.addresses()))
        win._refresh()
        assert "/later" not in win.text.toPlainText()
        win.pause.setChecked(False)
        assert "/later" in win.text.toPlainText()

        win._clear()
        assert win.table.rowCount() == 0 and w.osc_log.total == 0

        win.listen_box.setChecked(False)
        assert w.oscmon_rx is None and win.port.isEnabled()
    finally:
        w._oscmon_stop()
        win.close()


def test_monitor_port_cant_take_an_existing_port(qapp, make_window):
    w = make_window()

    class Fake:
        port = 9017
    w.tc_rx = Fake()
    try:
        assert "already Confidence's TruCue port" in w._oscmon_listen(9017)
        assert w.oscmon_rx is None
    finally:
        w.tc_rx = None


def test_trucue_and_millumin_messages_reach_the_monitor(qapp, make_window):
    w = make_window()
    w.osc_log.clear()
    w._on_tc_message("/trucue/clip", ("Intro",), True)
    w._on_mm_message("/millumin/selectedLayer/media/time", (12.5, 60.0), True)
    srcs = {s.address: s.source for s in w.osc_log.addresses()}
    assert srcs == {"/trucue/clip": "TruCue", "/millumin/selectedLayer/media/time": "Millumin"}


def test_label_tokens_show_osc_values():
    from dsan.clock.layout import expand_tokens
    from dsan.oscmon import display_args
    log = OscMonitorLog()
    log.add("x", "/ch/1/fader", (0.753211,))
    log.add("x", "/stage/title", ("Keynote: {clip}",))
    log.add("x", "/pos", (12, 0.5, "left"))
    ex = lambda t: expand_tokens(t, None, None, osc=log)
    assert ex("Fader {osc:/ch/1/fader}") == "Fader 0.753"
    assert ex("{osc:/stage/title}") == "Keynote: {clip}"           # text from OSC isn't expanded again
    assert ex("{osc:/pos}") == "12 0.5 left"
    assert ex("{osc:/pos#3} / {osc:/pos#1}") == "left / 12"
    assert ex("[{osc:/pos#9}] [{osc:/missing}]") == "[] []"        # nothing there: empty
    assert ex("{osc:bad}") == "{osc:bad}"                          # not an address: left alone
    assert expand_tokens("{osc:/a}", None, None, osc={"/a": [1, True]}) == "1 true"
    assert expand_tokens("{osc:/a}", None, None) == ""
    assert display_args((), None) == ""


def test_labels_read_the_monitor_log(qapp, make_window):
    w = make_window()
    assert w.frame().osc is w.osc_log
    w.osc_log.add("Monitor 9100", "/show/segment", ("Awards",))
    from dsan.clock.layout import expand_tokens
    assert expand_tokens("Now: {osc:/show/segment}", None, None, osc=w.frame().osc) == "Now: Awards"
    w.osc_log.clear()
