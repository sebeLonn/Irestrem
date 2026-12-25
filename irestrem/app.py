"""Application entry point."""

from __future__ import annotations

import signal
import sys

from PySide6.QtCore import QLockFile, Qt, QTimer
from PySide6.QtWidgets import QApplication

from irestrem.controller import Controller
from irestrem.i18n import set_language, tr
from irestrem.mac import MenuBar
from irestrem.store import DATA_DIR
from irestrem.ui import theme


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName('Irestrem')
    app.setStyle('Fusion')
    app.setStyleSheet(theme.STYLE)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(DATA_DIR / 'irestrem.lock'))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        print('Irestrem is already running.', file=sys.stderr)
        return 0

    controller = Controller(DATA_DIR)
    set_language(controller.settings.language)
    # Connected before the windows are, so they rebuild in the new language.
    controller.language_changed.connect(lambda: set_language(controller.settings.language))

    from irestrem.ui.overlay import Overlay, Toast
    from irestrem.ui.window import MainWindow
    window = MainWindow(controller)
    overlay = Overlay(controller)
    toast = Toast()
    controller.hint.connect(toast.show_hint)

    def open_window() -> None:
        window.show()
        window.raise_()
        window.activateWindow()

    menu = MenuBar([
        ('open', open_window),
        ('break_now', controller.start_break),
        ('pause', lambda: controller.set_paused(not controller.scheduler.paused)),
        None,
        ('quit', app.quit),
    ])
    app.setQuitOnLastWindowClosed(not menu.available)

    def update_menu() -> None:
        s = controller.scheduler
        seconds = int((s.break_remaining if s.in_break else s.remaining_s) + 0.5)
        menu.set_title(tr('paused') if s.paused else f'{seconds // 60:02d}:{seconds % 60:02d}')
        for key in ('open', 'break_now', 'quit'):
            menu.set_text(key, tr(key))
        menu.set_text('pause', tr('resume' if s.paused else 'pause'))

    controller.updated.connect(update_menu)

    def on_state(state) -> None:
        # Clicking the Dock icon brings a closed window back.
        if state == Qt.ApplicationActive and not overlay.screens and not window.isVisible():
            open_window()

    app.applicationStateChanged.connect(on_state)
    app.aboutToQuit.connect(controller.shutdown)
    signal.signal(signal.SIGINT, lambda *_: app.quit())

    open_window()
    QTimer.singleShot(0, controller.start)
    code = app.exec()
    menu.remove()
    return code
