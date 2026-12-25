"""Painted widgets."""

from __future__ import annotations

import math
from typing import List, Optional, Sequence

from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt
from PySide6.QtGui import (QColor, QPainter, QPainterPath, QPen, QPixmap,
                           QRadialGradient)
from PySide6.QtWidgets import (QAbstractButton, QComboBox, QFrame, QLabel, QSizePolicy,
                               QSpinBox, QToolTip, QWidget)

from irestrem.metrics import CLOSE_CM, FAR_CM, TOO_CLOSE_CM
from irestrem.ui import theme


def label(text: str = '', name: str = '', wrap: bool = False) -> QLabel:
    result = QLabel(text)
    if name:
        result.setObjectName(name)
    result.setWordWrap(wrap)
    return result


def rule() -> QFrame:
    result = QFrame()
    result.setObjectName('rule')
    return result


def draw_iris(p: QPainter, center: QPointF, radius: float, fraction: float,
              dim: float = 1.0) -> None:
    """An iris made of fibres. `fraction` of them are lit, clockwise from the top."""
    glow = QRadialGradient(center, radius * 1.12)
    glow.setColorAt(0.55, theme.color(theme.BURGUNDY_DEEP, 0.75 * dim))
    glow.setColorAt(1.0, theme.color(theme.BURGUNDY_DEEP, 0.0))
    p.setPen(Qt.NoPen)
    p.setBrush(glow)
    p.drawEllipse(center, radius * 1.12, radius * 1.12)

    count = 144
    width = max(1.2, radius * 0.0165)
    for i in range(count):
        angle = 2 * math.pi * i / count - math.pi / 2
        # Uneven fibre lengths keep it looking like an eye instead of a gauge.
        wave = 0.5 + 0.5 * math.sin(i * 2.399) * math.cos(i * 0.71)
        inner = radius * (0.70 + 0.045 * wave)
        outer = radius * (0.955 + 0.045 * math.sin(i * 1.7))
        lit = i < fraction * count
        if lit:
            tone = QColor(theme.BURGUNDY_LIGHT if i % 3 else theme.ROSE)
            tone.setAlphaF((0.95 if i % 3 else 0.8) * dim)
        else:
            tone = theme.color(theme.BURGUNDY, 0.34 * dim)
        p.setPen(QPen(tone, width, Qt.SolidLine, Qt.RoundCap))
        direction = QPointF(math.cos(angle), math.sin(angle))
        p.drawLine(center + direction * inner, center + direction * outer)

    pupil = QRadialGradient(center, radius * 0.68)
    pupil.setColorAt(0.0, QColor('#000000'))
    pupil.setColorAt(0.9, QColor('#070405'))
    pupil.setColorAt(1.0, theme.color('#070405', 0.0))
    p.setPen(Qt.NoPen)
    p.setBrush(pupil)
    p.drawEllipse(center, radius * 0.68, radius * 0.68)


class IrisTimer(QWidget):
    """Countdown inside an iris that fills as eye load builds up."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._fraction = 0.0
        self._time = '--:--'
        self._caption = ''
        self._dim = 1.0
        self.setMinimumSize(260, 260)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_state(self, fraction: float, time_text: str, caption: str, dimmed: bool) -> None:
        state = (min(max(fraction, 0.0), 1.0), time_text, caption, 0.45 if dimmed else 1.0)
        if state != (self._fraction, self._time, self._caption, self._dim):
            self._fraction, self._time, self._caption, self._dim = state
            self.setAccessibleName(f'{time_text} {caption}')
            self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        center = QRectF(self.rect()).center()
        radius = min(self.width(), self.height()) / 2 / 1.13
        draw_iris(p, center, radius, self._fraction, self._dim)
        p.setPen(QColor(theme.TEXT))
        p.setFont(theme.font(radius * 0.36, theme.QFont.DemiBold, digits=True))
        p.drawText(QRectF(center.x() - radius, center.y() - radius * 0.32,
                          radius * 2, radius * 0.46), Qt.AlignCenter, self._time)
        p.setPen(QColor(theme.TEXT_DIM))
        p.setFont(theme.font(max(12, radius * 0.095)))
        p.drawText(QRectF(center.x() - radius, center.y() + radius * 0.16,
                          radius * 2, radius * 0.2), Qt.AlignCenter, self._caption)


class DistanceRuler(QWidget):
    """Marks the current distance on a 20 to 100 cm scale."""

    LOW, HIGH = 20, 100

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._cm: Optional[float] = None
        self.setFixedHeight(40)

    def set_distance(self, cm: Optional[float]) -> None:
        if cm != self._cm:
            self._cm = cm
            self.update()

    def _x(self, cm: float) -> float:
        cm = min(max(cm, self.LOW), self.HIGH)
        return 7 + (self.width() - 14) * (cm - self.LOW) / (self.HIGH - self.LOW)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        y = 10
        bands = ((self.LOW, TOO_CLOSE_CM, theme.BURGUNDY_LIGHT),
                 (TOO_CLOSE_CM, CLOSE_CM, theme.BURGUNDY),
                 (CLOSE_CM, self.HIGH, theme.LINE))
        for low, high, tone in bands:
            p.setBrush(QColor(tone))
            p.drawRoundedRect(QRectF(self._x(low) + 1, y - 2, self._x(high) - self._x(low) - 2, 4), 2, 2)
        p.setFont(theme.font(11, digits=True))
        p.setPen(QColor(theme.TEXT_DIM))
        for cm in (TOO_CLOSE_CM, CLOSE_CM, FAR_CM):
            p.drawText(QRectF(self._x(cm) - 25, 21, 50, 16), Qt.AlignCenter, str(cm))
        if self._cm is not None:
            p.setPen(QPen(QColor(theme.BLACK), 2))
            p.setBrush(QColor(theme.TEXT))
            p.drawEllipse(QPointF(self._x(self._cm), y), 7, 7)


class Switch(QAbstractButton):
    def __init__(self, checked: bool, name: str, parent=None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setAccessibleName(name)
        self.setFixedSize(46, 26)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self._pos = 1.0 if checked else 0.0
        self._animation = QPropertyAnimation(self, b'position', self)
        self._animation.setDuration(140)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._slide)

    def _slide(self, on: bool) -> None:
        self._animation.stop()
        self._animation.setEndValue(1.0 if on else 0.0)
        self._animation.start()

    def _get_position(self) -> float:
        return self._pos

    def _set_position(self, value: float) -> None:
        self._pos = value
        self.update()

    position = Property(float, _get_position, _set_position)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        border = theme.ROSE if self.hasFocus() else theme.BURGUNDY if self.isChecked() else theme.LINE
        p.setPen(QPen(QColor(border), 1))
        p.setBrush(QColor(theme.BURGUNDY if self.isChecked() else theme.RAISED))
        p.drawRoundedRect(QRectF(1, 1, 44, 24), 12, 12)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.TEXT if self.isChecked() else theme.TEXT_DIM))
        p.drawEllipse(QPointF(13 + 20 * self._pos, 13), 8.5, 8.5)


def _chevron(widget: QWidget, x: float, y: float, direction: int) -> None:
    p = QPainter(widget)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(theme.TEXT_DIM), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline([QPointF(x - 4, y - 2 * direction), QPointF(x, y + 2 * direction),
                    QPointF(x + 4, y - 2 * direction)])


class ComboBox(QComboBox):
    def wheelEvent(self, event) -> None:
        event.ignore()   # scrolling the page must not change a setting

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        _chevron(self, self.width() - 17, self.height() / 2, 1)


class SpinBox(QSpinBox):
    def wheelEvent(self, event) -> None:
        event.ignore()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        _chevron(self, self.width() - 15, self.height() * 0.32, -1)
        _chevron(self, self.width() - 15, self.height() * 0.68, 1)


class BarChart(QWidget):
    """One value per day. None means nothing was measured that day."""

    LEFT, BOTTOM, TOP = 44, 44, 26

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._values: List[Optional[float]] = []
        self._labels: List[Sequence[str]] = []
        self._tips: List[str] = []
        self._hover = -1
        self.setMinimumHeight(230)
        self.setMouseTracking(True)

    def set_data(self, values, labels, tips) -> None:
        self._values, self._labels, self._tips = list(values), list(labels), list(tips)
        self._hover = -1
        self.update()

    def _slot(self) -> float:
        return (self.width() - self.LEFT) / max(len(self._values), 1)

    def mouseMoveEvent(self, event) -> None:
        index = int((event.position().x() - self.LEFT) // self._slot())
        index = index if 0 <= index < len(self._values) else -1
        if index != self._hover:
            self._hover = index
            self.update()
            if index >= 0 and self._values[index] is not None:
                QToolTip.showText(event.globalPosition().toPoint(), self._tips[index], self)
            else:
                QToolTip.hideText()

    def leaveEvent(self, _event) -> None:
        self._hover = -1
        self.update()

    @staticmethod
    def _step(top: float) -> float:
        """A round gridline step that gives two to four lines."""
        size = 10 ** math.floor(math.log10(max(top, 1) / 3))
        return max(1, next(size * m for m in (1, 2, 5, 10) if top / (size * m) <= 4))

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        base = self.height() - self.BOTTOM
        known = [v for v in self._values if v is not None]
        step = self._step(max(known, default=1))
        top = step * max(1, math.ceil(max(known, default=1) / step))
        height = base - self.TOP

        p.setFont(theme.font(11, digits=True))
        for i in range(int(top / step) + 1):
            y = base - height * i * step / top
            p.setPen(QPen(QColor(theme.LINE), 1))
            p.drawLine(QPointF(self.LEFT, y), QPointF(self.width(), y))
            p.setPen(QColor(theme.TEXT_DIM))
            p.drawText(QRectF(0, y - 8, self.LEFT - 10, 16),
                       Qt.AlignRight | Qt.AlignVCenter, f'{i * step:g}')

        slot = self._slot()
        bar = min(38, slot * 0.5)
        for i, value in enumerate(self._values):
            middle = self.LEFT + slot * (i + 0.5)
            if value:
                h = max(2.0, height * value / top)
                p.save()
                p.setClipRect(QRectF(middle - bar / 2 - 1, base - h - 1, bar + 2, h + 1))
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(theme.ROSE if i == self._hover else theme.BURGUNDY_LIGHT))
                p.drawRoundedRect(QRectF(middle - bar / 2, base - h, bar, h + 8), 4, 4)
                p.restore()
            weekday, day = self._labels[i]
            p.setPen(QColor(theme.TEXT))
            p.setFont(theme.font(12))
            p.drawText(QRectF(middle - slot / 2, base + 8, slot, 16), Qt.AlignCenter, weekday)
            p.setPen(QColor(theme.TEXT_DIM))
            p.setFont(theme.font(11))
            p.drawText(QRectF(middle - slot / 2, base + 24, slot, 16), Qt.AlignCenter, day)


class Preview(QLabel):
    """Mirrored camera picture with rounded corners."""

    def __init__(self, waiting: str, parent=None) -> None:
        super().__init__(waiting, parent)
        self.setAlignment(Qt.AlignCenter)
        self.setObjectName('dim')
        self.setFixedSize(420, 315)
        self._image = None

    def set_image(self, image) -> None:
        self._image = QPixmap.fromImage(image)
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 12, 12)
        p.fillPath(path, QColor(theme.PANEL))
        if self._image is None:
            p.end()
            super().paintEvent(event)
            return
        p.setClipPath(path)
        scaled = self._image.size().scaled(self.size(), Qt.KeepAspectRatioByExpanding)
        p.drawPixmap(QRectF((self.width() - scaled.width()) / 2,
                            (self.height() - scaled.height()) / 2,
                            scaled.width(), scaled.height()),
                     self._image, QRectF(self._image.rect()))
