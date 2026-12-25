"""Full-screen break and the small corner hint."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from irestrem import mac
from irestrem.controller import Controller
from irestrem.i18n import tr
from irestrem.ui import theme
from irestrem.ui.widgets import draw_iris, label
from irestrem.ui.window import button


class BreakScreen(QWidget):
    """Covers one display. Only the main one carries the buttons."""

    def __init__(self, controller: Controller, screen, main: bool) -> None:
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.c = controller
        self.main = main
        self.setObjectName('page')
        self.setWindowTitle(tr('rest_title'))
        self.setGeometry(screen.geometry())
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 40, 40, 64)
        root.addStretch()
        if main:
            actions = QHBoxLayout()
            actions.setSpacing(12)
            actions.addStretch()
            actions.addWidget(button(tr('snooze'), controller.snooze_break))
            actions.addWidget(button(tr('skip'), controller.skip_break))
            actions.addStretch()
            root.addLayout(actions)
        controller.updated.connect(self.update)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.c.skip_break()

    def closeEvent(self, event) -> None:
        # Cmd+W must not leave a break running without a screen.
        if self.c.scheduler.in_break:
            event.ignore()
            self.c.skip_break()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(theme.BLACK))
        s = self.c.scheduler
        radius = min(self.width(), self.height()) * 0.23
        center = QPointF(self.width() / 2, self.height() * 0.38)
        draw_iris(p, center, radius, s.break_remaining / s.break_s)
        p.setPen(QColor(theme.TEXT))
        p.setFont(theme.font(radius * 0.52, theme.QFont.DemiBold, digits=True))
        p.drawText(int(center.x() - radius), int(center.y() - radius), int(radius * 2),
                   int(radius * 2), Qt.AlignCenter, str(int(s.break_remaining + 0.99)))
        top = int(center.y() + radius * 1.3)
        p.setFont(theme.font(34, theme.QFont.DemiBold))
        p.drawText(0, top, self.width(), 46, Qt.AlignCenter, tr('rest_title'))
        p.setPen(QColor(theme.TEXT_DIM))
        p.setFont(theme.font(17))
        p.drawText(0, top + 52, self.width(), 28, Qt.AlignCenter, tr('rest_body'))


class Overlay:
    """Shows and hides break screens on every display."""

    def __init__(self, controller: Controller) -> None:
        self.c = controller
        self.screens = []
        controller.break_started.connect(self.show)
        controller.break_ended.connect(self.hide)

    def show(self) -> None:
        self.hide()
        primary = QGuiApplication.primaryScreen()
        for screen in QGuiApplication.screens():
            window = BreakScreen(self.c, screen, screen is primary)
            self.screens.append(window)
            window.show()
            mac.raise_above_everything(window)
            if window.main:
                window.raise_()
                window.activateWindow()
        if self.c.settings.sound:
            mac.play_sound('Glass')

    def hide(self) -> None:
        if self.screens and self.c.settings.sound:
            mac.play_sound('Tink')
        for window in self.screens:
            window.hide()
            window.deleteLater()
        self.screens = []


class Toast(QWidget):
    """A hint in the top right corner. It never takes keyboard focus."""

    def __init__(self) -> None:
        super().__init__(None, Qt.ToolTip | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedWidth(340)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 22, 18)
        self.text = label('', wrap=True)
        layout.addWidget(self.text)
        self._timer = QTimer(self, singleShot=True)
        self._timer.timeout.connect(self.hide)

    def show_hint(self, key: str) -> None:
        self.text.setText(tr(key))
        self.setFixedHeight(self.layout().heightForWidth(self.width()))
        area = QGuiApplication.primaryScreen().availableGeometry()
        self.move(area.right() - self.width() - 16, area.top() + 16)
        self.show()
        self._timer.start(7000)

    def mousePressEvent(self, _event) -> None:
        self.hide()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(self.rect().adjusted(1, 1, -1, -1), 12, 12)
        p.fillPath(path, QColor(theme.BURGUNDY_DEEP))
        p.setPen(QColor(theme.BURGUNDY))
        p.drawPath(path)
