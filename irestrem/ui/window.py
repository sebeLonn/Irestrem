"""Main window: Today, History and Settings."""

from __future__ import annotations

import datetime as dt

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QButtonGroup, QDialog, QFrame, QGridLayout,
                               QHBoxLayout, QMainWindow, QMessageBox, QPushButton,
                               QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from irestrem.controller import (CAM_ERROR, CAM_OFF, CAM_ON, CAM_STARTING,
                                 LOW_BLINK_RATE, Controller)
from irestrem.i18n import format_day, format_duration, format_weekday, tr
from irestrem.ui.widgets import (BarChart, ComboBox, DistanceRuler, IrisTimer, Preview,
                                 SpinBox, Switch, label, rule)


def set_text(widget, text: str) -> None:
    if widget.text() != text:
        widget.setText(text)


def button(text: str, on_click, name: str = '') -> QPushButton:
    result = QPushButton(text)
    result.setObjectName(name)
    result.setCursor(Qt.PointingHandCursor)
    result.setAutoDefault(False)
    result.clicked.connect(lambda: on_click())
    return result


class TodayPage(QWidget):
    calibrate_requested = Signal()

    def __init__(self, controller: Controller) -> None:
        super().__init__()
        self.c = controller
        self._totals_at = 0.0
        root = QVBoxLayout(self)
        root.setContentsMargins(36, 28, 36, 28)
        root.setSpacing(20)

        self.notice = label('', 'notice', wrap=True)
        root.addWidget(self.notice)

        middle = QHBoxLayout()
        middle.setSpacing(44)
        root.addLayout(middle, 1)

        left = QVBoxLayout()
        left.setSpacing(18)
        self.iris = IrisTimer()
        left.addWidget(self.iris, 1)
        actions = QHBoxLayout()
        actions.setSpacing(10)
        actions.addStretch()
        self.break_button = button(tr('break_now'), controller.start_break, 'primary')
        self.pause_button = button(
            tr('pause'), lambda: controller.set_paused(not controller.scheduler.paused))
        actions.addWidget(self.break_button)
        actions.addWidget(self.pause_button)
        actions.addStretch()
        left.addLayout(actions)
        middle.addLayout(left, 5)

        right = QVBoxLayout()
        right.setSpacing(0)
        right.addStretch()
        self.distance_value, self.distance_note = self._measure(right, tr('distance'))
        self.ruler = DistanceRuler()
        right.insertWidget(right.count() - 1, self.ruler)
        self._divider(right)
        self.blink_value, self.blink_note = self._measure(right, tr('blink'))
        self._divider(right)
        self.posture_value, self.posture_note = self._measure(right, tr('posture'))
        self.calibrate_button = button(tr('calibrate'), self.calibrate_requested.emit)
        right.addSpacing(14)
        right.addWidget(self.calibrate_button, 0, Qt.AlignLeft)
        right.addStretch()
        middle.addLayout(right, 4)

        root.addWidget(rule())
        totals = QHBoxLayout()
        self.totals = {}
        for key in ('screen_time', 'breaks', 'close_time', 'avg_distance'):
            column = QVBoxLayout()
            column.setSpacing(2)
            value = label('', 'section')
            column.addWidget(value)
            column.addWidget(label(tr(key), 'dim'))
            totals.addLayout(column, 1)
            self.totals[key] = value
        root.addLayout(totals)

    @staticmethod
    def _measure(layout, title: str):
        value, note = label('', 'value'), label('', 'dim', wrap=True)
        note.setMinimumHeight(20)
        layout.addWidget(label(title, 'dim'))
        layout.addWidget(value)
        layout.addWidget(note)
        return value, note

    @staticmethod
    def _divider(layout) -> None:
        layout.addSpacing(16)
        layout.addWidget(rule())
        layout.addSpacing(16)

    def refresh(self) -> None:
        c, s, r = self.c, self.c.scheduler, self.c.reading
        remaining = s.break_remaining if s.in_break else s.remaining_s
        minutes, seconds = divmod(int(remaining + 0.5), 60)
        caption = 'paused' if s.paused else 'away' if c.away else 'next_break'
        self.iris.set_state(s.load, f'{minutes:02d}:{seconds:02d}', tr(caption),
                            s.paused or c.away)
        set_text(self.pause_button, tr('resume' if s.paused else 'pause'))
        self.break_button.setEnabled(not s.in_break)

        show_notice = c.camera_state != CAM_ON and not s.paused
        self.notice.setVisible(show_notice)
        if show_notice:
            set_text(self.notice, tr(c.camera_state))

        measuring = c.camera_state == CAM_ON
        calibrated = c.settings.calibration is not None
        empty = tr('no_face') if measuring else ''
        if r.distance_cm is None:
            set_text(self.distance_value, '–')
            set_text(self.distance_note, empty)
        else:
            set_text(self.distance_value, f'{r.distance_cm:.0f} cm')
            worry = r.distance in ('too_close', 'close')
            set_text(self.distance_note,
                     tr(r.distance) if calibrated or worry else tr('approximate'))
        self.ruler.set_distance(r.distance_cm)

        if not measuring:
            set_text(self.blink_value, '–')
            set_text(self.blink_note, '')
        elif r.blink_rate is None:
            set_text(self.blink_value, '–')
            set_text(self.blink_note, tr('blink_measuring') if r.present else empty)
        else:
            set_text(self.blink_value, tr('per_min', n=round(r.blink_rate)))
            set_text(self.blink_note,
                     tr('blink_low' if r.blink_rate < LOW_BLINK_RATE else 'blink_ok'))

        if not r.present:
            set_text(self.posture_value, '–')
            set_text(self.posture_note, empty)
        elif r.posture is None:
            set_text(self.posture_value, tr('posture_unknown'))
            set_text(self.posture_note, tr('posture_hint'))
        else:
            set_text(self.posture_value, tr('posture_' + r.posture))
            set_text(self.posture_note, tr('posture_ok') if calibrated else '')
        self.calibrate_button.setVisible(measuring and not calibrated)

        now = dt.datetime.now().timestamp()
        if abs(now - self._totals_at) >= 5:
            self._totals_at = now
            day = c.history.day(dt.date.today())
            set_text(self.totals['screen_time'], format_duration(day.screen_s))
            set_text(self.totals['breaks'], str(day.breaks))
            set_text(self.totals['close_time'], format_duration(day.close_s))
            set_text(self.totals['avg_distance'],
                     f'{day.avg_distance:.0f} cm' if day.avg_distance else '–')


class HistoryPage(QWidget):
    METRICS = {
        'screen_time': ('chart_minutes', lambda d: d.screen_s / 60 if d.screen_s else None),
        'breaks': ('chart_count', lambda d: d.breaks if d.screen_s or d.breaks else None),
        'avg_distance': ('chart_cm', lambda d: d.avg_distance),
        'avg_blink': ('chart_blinks', lambda d: d.blink_rate),
    }

    def __init__(self, controller: Controller) -> None:
        super().__init__()
        self.c = controller
        self.weeks_back = 0
        self.metric = 'screen_time'
        root = QVBoxLayout(self)
        root.setContentsMargins(36, 28, 36, 28)
        root.setSpacing(18)

        top = QHBoxLayout()
        self.title = label('', 'title')
        top.addWidget(self.title)
        top.addStretch()
        top.addWidget(button(tr('earlier'), lambda: self._move(1)))
        self.later = button(tr('later'), lambda: self._move(-1))
        top.addWidget(self.later)
        root.addLayout(top)

        tabs = QHBoxLayout()
        tabs.setSpacing(8)
        group = QButtonGroup(self)
        for key in self.METRICS:
            tab = button(tr(key), lambda key=key: self._choose(key), 'tab')
            tab.setCheckable(True)
            tab.setChecked(key == self.metric)
            group.addButton(tab)
            tabs.addWidget(tab)
        tabs.addStretch()
        self.unit = label('', 'dim')
        tabs.addWidget(self.unit)
        root.addLayout(tabs)

        self.chart = BarChart()
        root.addWidget(self.chart, 1)
        self.empty = label(tr('no_history'), 'dim', wrap=True)
        self.empty.setAlignment(Qt.AlignCenter)
        root.addWidget(self.empty, 1)

        root.addWidget(rule())
        self.table = QGridLayout()
        self.table.setVerticalSpacing(7)
        columns = ('day', 'screen_time', 'breaks', 'close_time', 'avg_distance', 'avg_blink')
        for column, key in enumerate(columns):
            self.table.addWidget(label(tr(key), 'dim'), 0, column)
            self.table.setColumnStretch(column, 1)
        self.cells = [[label() for _ in columns] for _ in range(7)]
        for row, cells in enumerate(self.cells, 1):
            for column, cell in enumerate(cells):
                self.table.addWidget(cell, row, column)
        root.addLayout(self.table)

    def _move(self, weeks: int) -> None:
        self.weeks_back = max(0, self.weeks_back + weeks)
        self.refresh()

    def _choose(self, key: str) -> None:
        self.metric = key
        self.refresh()

    def refresh(self) -> None:
        end = dt.date.today() - dt.timedelta(weeks=self.weeks_back)
        days = self.c.history.last_days(7, end)
        self.title.setText(tr('this_week') if self.weeks_back == 0 else
                           f'{format_day(days[0].day)} – {format_day(days[-1].day)}')
        self.later.setEnabled(self.weeks_back > 0)

        unit, value_of = self.METRICS[self.metric]
        values = [value_of(d) for d in days]
        self.unit.setText(tr(unit))
        tips = [f'{format_weekday(d.day)} {format_day(d.day)}\n'
                + (format_duration(d.screen_s) if self.metric == 'screen_time'
                   else f'{v or 0:.0f} {tr(unit)}')
                for d, v in zip(days, values)]
        self.chart.set_data(values, [(format_weekday(d.day), format_day(d.day)) for d in days],
                            tips)
        has_data = any(v is not None for v in values)
        self.chart.setVisible(has_data)
        self.empty.setVisible(not has_data)

        for d, cells in zip(reversed(days), self.cells):
            texts = (f'{format_weekday(d.day)} {format_day(d.day)}',
                     format_duration(d.screen_s) if d.screen_s else '–',
                     str(d.breaks) if d.screen_s or d.breaks else '–',
                     format_duration(d.close_s) if d.screen_s else '–',
                     f'{d.avg_distance:.0f} cm' if d.avg_distance else '–',
                     tr('per_min', n=round(d.blink_rate)) if d.blink_rate is not None else '–')
            for cell, text in zip(cells, texts):
                cell.setText(text)


class SettingsPage(QScrollArea):
    calibrate_requested = Signal()

    def __init__(self, controller: Controller) -> None:
        super().__init__()
        self.c = controller
        s = controller.settings
        self.setWidgetResizable(True)
        page = QWidget()
        page.setObjectName('page')
        self.setWidget(page)
        self.rows = QVBoxLayout(page)
        self.rows.setContentsMargins(36, 28, 36, 28)
        self.rows.setSpacing(14)
        self.rows.addWidget(label(tr('settings'), 'title'))
        self.rows.addSpacing(6)

        self._row(tr('interval'), tr('interval_help'),
                  self._number(5, 60, 5, tr('min_unit'), 'interval_min'))
        self._row(tr('break_length'), '',
                  self._number(10, 120, 5, tr('sec_unit'), 'break_s'))
        self._row(tr('sound'), '', self._switch('sound', tr('sound')))
        self._row(tr('hints'), tr('hints_help'), self._switch('hints', tr('hints')))
        self._row(tr('use_camera'), tr('camera_help'),
                  self._switch('camera_enabled', tr('use_camera')))
        cameras = self._choice([(tr('camera_n', n=i + 1), i) for i in range(max(3, s.camera_index + 1))],
                               s.camera_index, 'camera_index')
        self._row(tr('camera'), '', cameras)
        self.calibration = label('', 'dim')
        self._row(tr('calibration'), self.calibration,
                  button(tr('calibrate'), self.calibrate_requested.emit))
        self._row(tr('language'), '',
                  self._choice([('Türkçe', 'tr'), ('English', 'en')], s.language, 'language'))
        self._row(tr('data'), '', button(tr('clear_history'), self._clear), last=True)
        self.rows.addStretch()

    def _row(self, title: str, help_text, control: QWidget, last: bool = False) -> None:
        row = QHBoxLayout()
        row.setSpacing(24)
        texts = QVBoxLayout()
        texts.setSpacing(3)
        texts.addWidget(label(title))
        if help_text:
            texts.addWidget(help_text if isinstance(help_text, QWidget)
                            else label(help_text, 'dim', wrap=True))
        row.addLayout(texts, 1)
        row.addWidget(control, 0, Qt.AlignVCenter)
        self.rows.addLayout(row)
        if not control.accessibleName():
            control.setAccessibleName(title)
        if not last:
            self.rows.addWidget(rule())

    def _number(self, low: int, high: int, step: int, suffix: str, field: str) -> SpinBox:
        box = SpinBox()
        box.setRange(low, high)
        box.setSingleStep(step)
        box.setSuffix(suffix)
        box.setKeyboardTracking(False)
        box.setValue(getattr(self.c.settings, field))
        box.valueChanged.connect(lambda v: self.c.change_settings(**{field: v}))
        return box

    def _switch(self, field: str, name: str) -> Switch:
        switch = Switch(getattr(self.c.settings, field), name)
        switch.toggled.connect(lambda on: self.c.change_settings(**{field: on}))
        return switch

    def _choice(self, options, current, field: str) -> ComboBox:
        box = ComboBox()
        for text, value in options:
            box.addItem(text, value)
        box.setCurrentIndex(box.findData(current))
        box.activated.connect(lambda _: self.c.change_settings(**{field: box.currentData()}))
        return box

    def _clear(self) -> None:
        box = QMessageBox(self)
        box.setText(tr('clear_confirm'))
        yes = box.addButton(tr('delete'), QMessageBox.DestructiveRole)
        box.setDefaultButton(box.addButton(tr('cancel'), QMessageBox.RejectRole))
        box.exec()
        if box.clickedButton() is yes:
            self.c.history.clear()

    def refresh(self) -> None:
        set_text(self.calibration,
                 tr('calibrated' if self.c.settings.calibration else 'not_calibrated'))


class CalibrationDialog(QDialog):
    def __init__(self, controller: Controller, parent=None) -> None:
        super().__init__(parent)
        self.c = controller
        self.setWindowTitle(tr('calibration'))
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)
        self.preview = Preview(tr('preview_wait'))
        root.addWidget(self.preview)
        steps = label(tr('cal_steps'), wrap=True)
        steps.setFixedWidth(420)
        root.addWidget(steps)
        self.error = label('', 'notice', wrap=True)
        self.error.setFixedWidth(420)
        self.error.hide()
        root.addWidget(self.error)
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button(tr('cancel'), self.reject))
        save = button(tr('cal_save'), self._save, 'primary')
        save.setDefault(True)
        save.setFocus()
        actions.addWidget(save)
        root.addLayout(actions)
        controller.frame_ready.connect(self.preview.set_image)
        controller.set_preview(True)
        self.finished.connect(lambda _: controller.set_preview(False))

    def _save(self) -> None:
        if self.c.calibrate():
            self.accept()
            return
        measuring = self.c.camera_state in (CAM_ON, CAM_STARTING, CAM_ERROR)
        self.error.setText(tr('cal_failed') if measuring else tr(self.c.camera_state or CAM_OFF))
        self.error.show()
        self.adjustSize()


class MainWindow(QMainWindow):
    def __init__(self, controller: Controller) -> None:
        super().__init__()
        self.c = controller
        self.setWindowTitle('Irestrem')
        self.setMinimumSize(900, 660)
        self.resize(980, 700)
        self._build()
        controller.updated.connect(self.refresh)
        # Rebuild after the language menu has finished closing.
        controller.language_changed.connect(self._build, Qt.QueuedConnection)

    def _build(self) -> None:
        index = self.stack.currentIndex() if hasattr(self, 'stack') else 0
        central = QWidget()
        row = QHBoxLayout(central)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName('sidebar')
        sidebar.setFixedWidth(184)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 28, 14, 20)
        side.setSpacing(4)
        brand = label('Irestrem', 'brand')
        brand.setContentsMargins(14, 0, 0, 18)
        side.addWidget(brand)

        self.today = TodayPage(self.c)
        self.history = HistoryPage(self.c)
        self.settings = SettingsPage(self.c)
        self.stack = QStackedWidget()
        self.nav = QButtonGroup(self)
        for i, (key, page) in enumerate((('today', self.today), ('history', self.history),
                                         ('settings', self.settings))):
            self.stack.addWidget(page)
            item = button(tr(key), lambda i=i: self.show_page(i), 'nav')
            item.setCheckable(True)
            item.setFocusPolicy(Qt.TabFocus)
            self.nav.addButton(item, i)
            side.addWidget(item)
        side.addStretch()
        self.today.calibrate_requested.connect(self.open_calibration)
        self.settings.calibrate_requested.connect(self.open_calibration)

        row.addWidget(sidebar)
        row.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.show_page(index)
        self.stack.setFocus()

    def show_page(self, index: int) -> None:
        self.nav.button(index).setChecked(True)
        self.stack.setCurrentIndex(index)
        self.stack.currentWidget().refresh()

    def refresh(self) -> None:
        # History is drawn when opened, so that hovering is not interrupted.
        if self.isVisible() and self.stack.currentWidget() is not self.history:
            self.stack.currentWidget().refresh()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.stack.currentWidget().refresh()

    def open_calibration(self) -> None:
        CalibrationDialog(self.c, self).exec()
        self.stack.currentWidget().refresh()

    def closeEvent(self, event) -> None:
        # The app keeps running in the menu bar.
        event.ignore()
        self.hide()
