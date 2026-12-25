"""Burgundy and black."""

from PySide6.QtGui import QColor, QFont

BLACK = '#0B0708'
PANEL = '#130C0E'
RAISED = '#1F1317'
LINE = '#332024'
BURGUNDY_DEEP = '#430A1A'
BURGUNDY = '#7D1230'
BURGUNDY_LIGHT = '#B02A47'
ROSE = '#DE7F8E'       # small accent text on black
TEXT = '#F5EDEF'
TEXT_DIM = '#AD979E'


def font(size: float, weight=QFont.Normal, digits: bool = False) -> QFont:
    result = QFont()
    result.setPixelSize(int(size))
    result.setWeight(weight)
    if digits:
        result.setFeature(QFont.Tag('tnum'), 1)   # digits keep their place as they change
    return result


def color(value: str, alpha: float = 1.0) -> QColor:
    result = QColor(value)
    result.setAlphaF(alpha)
    return result


STYLE = f"""
QWidget {{ color: {TEXT}; font-size: 14px; }}
QMainWindow, QDialog, #page {{ background: {BLACK}; }}
QLabel {{ background: transparent; }}
#sidebar {{ background: {PANEL}; border-right: 1px solid {LINE}; }}
#brand {{ font-size: 19px; font-weight: 600; }}
#title {{ font-size: 26px; font-weight: 600; }}
#section {{ font-size: 15px; font-weight: 600; }}
#value {{ font-size: 24px; font-weight: 600; }}
#dim {{ color: {TEXT_DIM}; font-size: 13px; }}
#notice {{ background: {BURGUNDY_DEEP}; border-radius: 8px; padding: 10px 14px; font-size: 13px; }}
#rule {{ background: {LINE}; max-height: 1px; min-height: 1px; border: none; }}

QPushButton {{ background: {RAISED}; border: 1px solid {LINE}; border-radius: 8px;
               padding: 9px 18px; }}
QPushButton:hover {{ background: #2B1A20; }}
QPushButton:pressed {{ background: {BURGUNDY_DEEP}; }}
QPushButton:focus {{ border: 1px solid {ROSE}; }}
QPushButton:disabled {{ color: #6B5A60; }}
QPushButton#primary {{ background: {BURGUNDY}; border-color: {BURGUNDY}; font-weight: 600; }}
QPushButton#primary:hover {{ background: #96193C; }}
QPushButton#primary:focus {{ border: 1px solid {ROSE}; }}
QPushButton#nav {{ background: transparent; border: 1px solid transparent; text-align: left;
                   padding: 10px 14px; color: {TEXT_DIM}; }}
QPushButton#nav:hover {{ color: {TEXT}; }}
QPushButton#nav:checked {{ background: {BURGUNDY_DEEP}; color: {TEXT}; font-weight: 600; }}
QPushButton#nav:focus {{ border: 1px solid {BURGUNDY_LIGHT}; }}
QPushButton#tab {{ padding: 7px 14px; color: {TEXT_DIM}; }}
QPushButton#tab:checked {{ background: {BURGUNDY}; border-color: {BURGUNDY}; color: {TEXT}; }}

QSpinBox, QComboBox {{ background: {RAISED}; border: 1px solid {LINE}; border-radius: 8px;
                       padding: 7px 10px; min-width: 110px;
                       selection-background-color: {BURGUNDY}; }}
QSpinBox:focus, QComboBox:focus {{ border: 1px solid {ROSE}; }}
QComboBox::drop-down, QSpinBox::up-button, QSpinBox::down-button {{
    background: transparent; border: none; width: 26px; }}
QComboBox QAbstractItemView {{ background: {RAISED}; border: 1px solid {LINE};
                               selection-background-color: {BURGUNDY}; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {RAISED}; color: {TEXT}; border: 1px solid {LINE}; padding: 6px; }}
"""
