"""The OSC monitor window: every OSC message that reaches Confidence, live.

A table with one row per address (last value, how many, how often, from where)
and a scrolling log underneath. Messages come from Confidence's own OSC ports —
OSC in, TruCue, Millumin — and from an optional monitor port that only listens.
"""
from __future__ import annotations

import datetime as _dt
import time
from typing import Callable, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                             QPlainTextEdit, QPushButton, QSpinBox, QSplitter, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)

from ..oscmon import OscMonitorLog, format_args

COLUMNS = ("Address", "Last value", "Count", "Per second", "From", "Last seen")


def _age(seconds: float) -> str:
    if seconds < 1:
        return "now"
    if seconds < 60:
        return f"{int(seconds)} s ago"
    if seconds < 3600:
        return f"{int(seconds // 60)} min ago"
    return f"{int(seconds // 3600)} h ago"


class OscMonitorWindow(QWidget):
    """``listen(port)`` starts the monitor port and returns an error text or None;
    ``stop()`` closes it; ``status()`` describes what is listening."""

    def __init__(self, log: OscMonitorLog, listen: Callable[[int], Optional[str]], stop: Callable[[], None],
                 status: Callable[[], str], port: int = 9100, listening: bool = False):
        super().__init__(None, Qt.WindowType.Window)
        self.setWindowTitle("OSC Monitor")
        self.resize(900, 620)
        self.log = log
        self._listen, self._stop, self._status = listen, stop, status
        self._seq = 0
        mono = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)

        v = QVBoxLayout(self)
        top = QHBoxLayout()
        self.listen_box = QCheckBox("Listen on UDP port")
        self.listen_box.setToolTip("A port that only records what arrives, for OSC that isn't meant for "
                                   "Confidence. Point any OSC sender at this computer and this port.")
        self.port = QSpinBox()
        self.port.setRange(1024, 65535)
        self.port.setValue(port)
        top.addWidget(self.listen_box)
        top.addWidget(self.port)
        top.addSpacing(12)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Filter addresses, e.g. /ch/ or fader")
        self.filter.setClearButtonEnabled(True)
        top.addWidget(self.filter, 1)
        self.pause = QPushButton("Pause")
        self.pause.setCheckable(True)
        self.pause.setToolTip("Freeze the log and table to read them; messages are still recorded")
        clear = QPushButton("Clear")
        clear.clicked.connect(self._clear)
        top.addWidget(self.pause)
        top.addWidget(clear)
        v.addLayout(top)

        self.status_label = QLabel("")
        self.status_label.setObjectName("dim")
        self.status_label.setWordWrap(True)
        v.addWidget(self.status_label)

        split = QSplitter(Qt.Orientation.Vertical)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(self.table.fontMetrics().height() + 6)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setFont(mono)
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        h.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for c in range(2, len(COLUMNS)):
            h.setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setColumnWidth(0, 260)
        split.addWidget(self.table)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setMaximumBlockCount(3000)
        self.text.setFont(mono)
        self.text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        split.addWidget(self.text)
        split.setSizes([330, 260])
        v.addWidget(split, 1)

        self.listen_box.setChecked(listening)
        self.port.setEnabled(not listening)
        self.listen_box.toggled.connect(self._toggle_listen)
        self.filter.textChanged.connect(self._refilter)
        self.pause.toggled.connect(lambda on: (self.pause.setText("Resume" if on else "Pause"),
                                               None if on else self._refresh()))

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh)
        self._timer.start(200)
        self._refresh()

    # ── controls ────────────────────────────────────────────────────────────────

    def _toggle_listen(self, on: bool):
        if on:
            err = self._listen(self.port.value())
            if err:
                self.listen_box.blockSignals(True)
                self.listen_box.setChecked(False)
                self.listen_box.blockSignals(False)
                self.status_label.setText(err)
                return
        else:
            self._stop()
        self.port.setEnabled(not on)
        self._refresh(force=True)

    def set_listening(self, on: bool):
        """Follow the app (e.g. settings restored) without starting anything."""
        self.listen_box.blockSignals(True)
        self.listen_box.setChecked(on)
        self.listen_box.blockSignals(False)
        self.port.setEnabled(not on)

    def _clear(self):
        self.log.clear()
        self.text.clear()
        self.table.setRowCount(0)
        self._seq = self.log.seq

    def _matches(self, address: str) -> bool:
        f = self.filter.text().strip().lower()
        return not f or f in address.lower()

    def _refilter(self):
        self.text.clear()
        self._seq = 0
        self._refresh(force=True)

    # ── refresh ─────────────────────────────────────────────────────────────────

    @staticmethod
    def _line(e) -> str:
        ts = _dt.datetime.fromtimestamp(e.t).strftime("%H:%M:%S.%f")[:-3]
        args = format_args(e.args)
        return f"{ts}  {e.address}{'  ' + args if args else ''}    ← {e.source}"

    def _refresh(self, force: bool = False):
        self.status_label.setText(f"{self._status()} · {self.log.total} messages")
        if self.pause.isChecked() and not force:
            return
        new = self.log.since(self._seq)
        if new:
            self._seq = new[-1].seq
            lines = [self._line(e) for e in new if self._matches(e.address)]
            if lines:
                bar = self.text.verticalScrollBar()
                at_end = bar.value() >= bar.maximum() - 4
                self.text.appendPlainText("\n".join(lines[-3000:]))
                if at_end:
                    bar.setValue(bar.maximum())
        now = time.time()
        rows = [s for s in self.log.addresses() if self._matches(s.address)]
        self.table.setUpdatesEnabled(False)
        self.table.setRowCount(len(rows))
        for r, s in enumerate(rows):
            vals = (s.address, format_args(s.args, 120), str(s.count), f"{s.rate(now):.1f}", s.source,
                    _age(now - s.last))
            for c, val in enumerate(vals):
                item = self.table.item(r, c)
                if item is None:
                    item = QTableWidgetItem(val)
                    if c in (2, 3):
                        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.table.setItem(r, c, item)
                elif item.text() != val:
                    item.setText(val)
        self.table.setUpdatesEnabled(True)


__all__ = ["OscMonitorWindow"]
