"""Riding through lost Limitimer packets, and the signal-quality reading."""
import time

from dsan.limitimer import Flywheel, LimitimerState, Program, advance
from test_ltcontrol import make_window, pump, qapp  # noqa: F401  (fixtures)


def state(elapsed, running=True, total=300, cont=False):
    p1 = Program(1, 1 if running else 0, total, 0, elapsed)
    return LimitimerState(programs=(p1,) + tuple(Program(i) for i in (2, 3, 4)),
                          continue_after_zero=cont)


def shown(f, t):
    return f.view(t).programs[0].elapsed


def test_advance_moves_running_programs_only():
    st = LimitimerState(programs=(Program(1, 1, 300, 0, 10), Program(2, 0, 300, 0, 5),
                                  Program(3), Program(4)))
    out = advance(st, 2)
    assert [p.elapsed for p in out.programs] == [12, 5, 0, 0]
    assert advance(st, 0) is st


def test_advance_holds_at_zero_unless_it_continues():
    assert advance(state(299), 3).programs[0].elapsed == 300            # DIP 5 off: stops at zero
    assert advance(state(299, cont=True), 3).programs[0].elapsed == 302
    assert advance(state(310), 2).programs[0].elapsed == 312            # already past zero: keeps counting


def test_flywheel_fills_in_lost_seconds_and_hands_back():
    f = Flywheel()
    f.update(state(10), 0.0)
    f.update(state(11), 1.0)
    assert shown(f, 2.1) == 11            # a little late is fine
    assert shown(f, 2.2) == 12            # then the missing second is filled in
    assert shown(f, 3.2) == 13
    f.update(state(13), 3.3)              # the real data agrees: no jump
    assert shown(f, 3.3) == 13
    assert shown(f, 4.1) == 13            # and the next second is still due at 4.0 + grace
    f.update(state(14), 4.05)
    assert shown(f, 4.2) == 14


def test_flywheel_gives_up_after_max_gap():
    f = Flywheel(max_gap=3)
    f.update(state(10), 0.0)
    assert shown(f, 10.0) == 13


def test_flywheel_leaves_a_stopped_clock_alone():
    f = Flywheel()
    f.update(state(10, running=False), 0.0)
    assert shown(f, 5.0) == 10
    f.update(None, 6.0)
    assert f.view(7.0) is None


def test_flywheel_takes_a_real_jump_back():
    f = Flywheel()
    f.update(state(10), 0.0)
    assert shown(f, 1.5) == 11
    f.update(state(10, running=False), 1.6)   # it was paused all along
    assert shown(f, 3.0) == 10


def test_frame_shows_the_filled_in_time(qapp, make_window):
    w = make_window()
    w.limitimer = object()
    w._on_lt_state(state(10))
    t0 = time.monotonic()
    assert w.frame().state.programs[0].elapsed == 10
    w.lt_fly._since = t0 - 2.5                 # as if no new second arrived for 2.5 s
    assert w.frame().state.programs[0].elapsed == 12
    w.limitimer = None


def test_frame_follows_a_state_set_elsewhere(qapp, make_window):
    w = make_window()
    w.lt_state = state(42, running=False)     # not through _on_lt_state
    assert w.frame().state.programs[0].elapsed == 42
    w.lt_state = None
    assert w.frame().state is None


class FakeLT:
    def __init__(self):
        self.stats = {"packets": 0, "errors": 0}


def test_signal_quality_reading(qapp, make_window):
    w = make_window()
    lt = FakeLT()
    w.limitimer = lt
    w._sample_lt_quality()                     # baseline
    assert w.lt_signal() is None
    for _ in range(4):
        lt.stats["packets"] += 2
        lt.stats["errors"] += 4
        w._sample_lt_quality()
    assert abs(w.lt_signal() - 1 / 3) < 1e-9
    lt.stats["packets"] = 0                     # a new device: start over
    w._sample_lt_quality()
    assert w.lt_signal() is None
    w.limitimer = None


def test_status_line_warns_about_a_bad_line(qapp, make_window):
    from dsan.devices import LinkState
    w = make_window()
    lt = FakeLT()
    lt.port, lt.last_error = "/dev/cu.usbserial-A1", None
    saved = (w.refs.get("lt"), w.want.get("lt"))
    w.limitimer, w.lt_link = lt, LinkState.LIVE
    w.refs["lt"], w.want["lt"] = object(), True    # an adapter is picked and connected
    w.demo = False
    assert not w.emulating
    try:
        w.lt_quality = [(2, 4)] * 5
        w._update_activity()
        assert "only 33% of packets arrive intact" in w.lt_status.text()
        w.lt_quality = [(5, 0)] * 5
        w._update_activity()
        assert w.lt_status.text().endswith("Connected")
    finally:
        w.limitimer, w.lt_link = None, LinkState.CLOSED
        w.refs["lt"], w.want["lt"] = saved
