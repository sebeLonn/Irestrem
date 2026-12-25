"""Draws the app icon from the same iris the interface uses.

    QT_QPA_PLATFORM=offscreen python tools/make_icon.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPainterPath

from irestrem.ui import theme
from irestrem.ui.widgets import draw_iris


def draw(size: int) -> QImage:
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    margin = size * 0.098
    side = size - 2 * margin
    path = QPainterPath()
    path.addRoundedRect(QRectF(margin, margin, side, side), side * 0.225, side * 0.225)
    p.fillPath(path, QColor(theme.BLACK))
    p.setClipPath(path)
    center = QPointF(size / 2, size / 2)
    draw_iris(p, center, side * 0.4, 1.0)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(theme.TEXT))
    p.drawEllipse(center + QPointF(side * 0.085, -side * 0.095), side * 0.036, side * 0.036)
    p.end()
    return image


def main() -> None:
    app = QGuiApplication([])
    draw(512).save(str(ROOT / 'AppIcon.png'))
    with tempfile.TemporaryDirectory() as folder:
        iconset = Path(folder) / 'AppIcon.iconset'
        iconset.mkdir()
        for size in (16, 32, 128, 256, 512):
            draw(size).save(str(iconset / f'icon_{size}x{size}.png'))
            draw(size * 2).save(str(iconset / f'icon_{size}x{size}@2x.png'))
        subprocess.run(['iconutil', '-c', 'icns', str(iconset), '-o',
                        str(ROOT / 'AppIcon.icns')], check=True)
    del app


if __name__ == '__main__':
    main()
