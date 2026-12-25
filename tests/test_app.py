"""Runs the controller and windows without a display or camera."""

import datetime as dt
import os
import string
import time

os.environ['QT_QPA_PLATFORM'] = 'offscreen'

import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from irestrem import i18n
from irestrem.controller import CAM_ERROR, CAM_OFF, CAM_ON, CAM_STARTING, Controller
from irestrem.metrics import FaceSample
from irestrem.ui import overlay as overlay_module
from irestrem.ui.window import CalibrationDialog, MainWindow


@pytest.fixture(scope='session')
def qt():
    yield QApplication.instance() or QApplication([])


class Clock:
    now = dt.datetime(2026, 12, 25, 10).timestamp()

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def controller(qt, tmp_path, clock):
    c = Controller(tmp_path, clock=clock)
    c.settings.camera_enabled = False
    i18n.set_language('tr')
    yield c
    c.shutdown()


def live(c, clock, seconds, face=True, raw=37.5, roll=0.0):
    for _ in range(int(seconds * 2)):
        clock.now += 0.5
        for i in range(8):
            t = clock.now + i / 16
            c.on_sample(FaceSample(t, raw, roll, 0.5, 0.1) if face else FaceSample(t))
        c.tick()


def test_break_cycle_and_history(controller, clock):
    started, ended = [], []
    controller.break_started.connect(lambda: started.append(1))
    controller.break_ended.connect(lambda: ended.append(1))
    controller.settings.interval_min = controller.scheduler.interval_min = 5
    live(controller, clock, 302)
    assert started == [1] and controller.scheduler.in_break
    live(controller, clock, 21)
    assert ended == [1] and not controller.scheduler.in_break
    day = controller.history.day(dt.date(2026, 12, 25))
    assert day.breaks == 1
    assert day.screen_s == pytest.approx(302, abs=3)
    assert day.avg_distance == pytest.approx(60, abs=0.5)


def test_nobody_at_desk_records_nothing(controller, clock):
    live(controller, clock, 120, face=False)
    assert controller.away
    assert controller.history.day(dt.date(2026, 12, 25)).screen_s < 5
    assert controller.scheduler.load < 0.01


def test_without_camera_it_is_a_plain_timer(controller, clock):
    assert controller.camera_state == CAM_OFF
    for _ in range(120):
        clock.now += 1
        controller.tick()
    assert controller.scheduler.remaining_s == pytest.approx(18 * 60)


def test_silent_camera_is_reported(controller, clock):
    live(controller, clock, 5)
    assert controller.camera_state == CAM_ON
    for _ in range(12):
        clock.now += 0.5
        controller.tick()
    assert controller.camera_state == CAM_ERROR


def test_hints_wait_and_do_not_repeat(controller, clock):
    hints = []
    controller.hint.connect(hints.append)
    live(controller, clock, 15, raw=20)
    assert hints == []
    live(controller, clock, 10, raw=20)
    assert hints == ['hint_close']
    live(controller, clock, 60, raw=20)
    assert hints == ['hint_close']


def test_hints_can_be_turned_off(controller, clock):
    hints = []
    controller.hint.connect(hints.append)
    controller.change_settings(hints=False)
    live(controller, clock, 60, raw=20)
    assert hints == []


def test_calibration_is_remembered(controller, clock, tmp_path):
    assert not controller.calibrate()
    live(controller, clock, 3, raw=30)
    assert controller.calibrate()
    live(controller, clock, 3, raw=30)
    assert controller.reading.distance_cm == pytest.approx(60)
    again = Controller(tmp_path)
    assert again.settings.calibration == controller.settings.calibration
    again.shutdown()


def test_windows_open_and_change_language(controller, clock, qt):
    window = MainWindow(controller)
    controller.language_changed.connect(
        lambda: i18n.set_language(controller.settings.language))
    window.show()
    live(controller, clock, 3)
    for page in range(3):
        window.show_page(page)
        window.grab()
    controller.change_settings(language='en')
    i18n.set_language('en')
    qt.processEvents()
    assert window.nav.button(0).text() == 'Today'
    assert window.stack.currentIndex() == 2
    dialog = CalibrationDialog(controller, window)
    dialog._save()
    assert dialog.result() == 1
    window.hide()


def test_break_covers_the_screen_until_it_ends(controller, qt, monkeypatch):
    monkeypatch.setattr(overlay_module.mac, 'raise_above_everything', lambda w: None)
    monkeypatch.setattr(overlay_module.mac, 'play_sound', lambda n: None)
    overlay = overlay_module.Overlay(controller)
    controller.start_break()
    assert len(overlay.screens) == len(qt.screens())
    overlay.screens[0].grab()
    controller.snooze_break()
    assert overlay.screens == []
    assert controller.scheduler.remaining_s == 300


def test_permission_starts_the_camera_and_pause_releases_it(controller, qt, tmp_path, monkeypatch):
    """Runs the real camera thread, reading a video file in place of a webcam."""
    import cv2

    from irestrem import camera
    path = str(tmp_path / 'video.mp4')
    video = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*'mp4v'), 30, (640, 480))
    for _ in range(300):
        video.write(np.zeros((480, 640, 3), np.uint8))
    video.release()
    open_video = cv2.VideoCapture
    monkeypatch.setattr(camera.cv2, 'VideoCapture', lambda index: open_video(path))
    answers = iter(['asking', 'granted', 'granted'])
    monkeypatch.setattr(camera, 'camera_permission', lambda on_answer: next(answers))

    def wait_for(condition):
        deadline = time.monotonic() + 10
        while not condition() and time.monotonic() < deadline:
            qt.processEvents()
            time.sleep(0.01)
        assert condition()

    frames = []
    controller.frame_ready.connect(frames.append)
    controller.set_preview(True)
    controller.settings.camera_enabled = True
    controller.start()
    assert controller.camera_state == CAM_STARTING
    controller._permission_answered.emit(True)
    wait_for(lambda: controller.camera_state == CAM_ON and frames)
    controller.set_paused(True)
    assert controller.camera_state == CAM_OFF and controller._camera is None
    controller.set_paused(False)
    wait_for(lambda: controller.camera_state == CAM_ON)


def test_every_text_has_matching_placeholders():
    def names(text):
        return {n for _, n, _, _ in string.Formatter().parse(text) if n}
    for key, (turkish, english) in i18n.TEXTS.items():
        assert turkish and english, key
        assert names(turkish) == names(english), key


def test_model_loads_and_finds_no_face_in_an_empty_frame():
    from irestrem.vision import FaceAnalyzer
    analyzer = FaceAnalyzer()
    sample = analyzer.analyze(np.zeros((480, 640, 3), np.uint8), 1.0)
    analyzer.close()
    assert not sample.has_face
