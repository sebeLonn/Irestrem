"""Connects camera, scheduler, history and settings. Knows nothing about widgets."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, Optional

from PySide6.QtCore import QObject, QTimer, Signal, Slot
from PySide6.QtGui import QImage

from irestrem.metrics import (POSTURE_SLOUCHED, POSTURE_TILTED, Analyzer,
                              FaceSample, Reading)
from irestrem.scheduler import CLOSE, MAX_TICK_S, TOO_CLOSE, BreakEvent, BreakScheduler
from irestrem.store import History, Settings

TICK_MS = 500
STALE_S = 5.0
LOW_BLINK_RATE = 8

# hint: (seconds the state must last, seconds before the same hint repeats)
HINTS = {'hint_close': (20, 600), 'hint_posture': (45, 900), 'hint_blink': (90, 1200)}
HINT_GAP_S = 120

CAM_OFF, CAM_STARTING, CAM_ON, CAM_DENIED, CAM_ERROR = (
    'cam_off', 'cam_starting', 'cam_on', 'cam_denied', 'cam_error')


class Controller(QObject):
    updated = Signal()
    break_started = Signal()
    break_ended = Signal()
    hint = Signal(str)
    frame_ready = Signal(QImage)
    language_changed = Signal()
    _permission_answered = Signal(bool)

    def __init__(self, data_dir: Path, parent=None, clock=time.time) -> None:
        super().__init__(parent)
        self._settings_path = data_dir / 'settings.json'
        self.settings = Settings.load(self._settings_path)
        self.history = History(data_dir / 'history.sqlite3')
        self.scheduler = BreakScheduler(self.settings.interval_min, self.settings.break_s)
        self.analyzer = Analyzer(self.settings.calibration)
        self.camera_state = CAM_OFF
        self._camera = None
        self._preview = False
        self._last_sample_at = 0.0
        self._clock = clock
        self._last_tick = clock()
        self._blinks_seen = 0
        self._state_since: Dict[str, float] = {}
        self._hinted_at: Dict[str, float] = {}
        self._last_hint_at = float('-inf')
        self._permission_answered.connect(self._on_permission)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.tick)

    # Lifecycle

    def start(self) -> None:
        self._last_tick = self._clock()
        self._timer.start(TICK_MS)
        self._apply_camera()

    def shutdown(self) -> None:
        self._timer.stop()
        self._stop_camera()
        self.history.close()

    # What the interface reads

    @property
    def reading(self) -> Reading:
        return self.analyzer.reading if self.camera_state == CAM_ON else Reading()

    @property
    def away(self) -> bool:
        return self.camera_state == CAM_ON and not self.reading.present

    # Actions

    def start_break(self) -> None:
        if not self.scheduler.in_break:
            self.scheduler.start_break()
            self.break_started.emit()
            self.updated.emit()

    def skip_break(self) -> None:
        self._break_over(self.scheduler.skip_break())

    def snooze_break(self) -> None:
        self.scheduler.snooze()
        self.break_ended.emit()
        self.updated.emit()

    def set_paused(self, paused: bool) -> None:
        self.scheduler.paused = paused
        self._apply_camera()
        self.updated.emit()

    def set_preview(self, on: bool) -> None:
        self._preview = on
        if self._camera:
            self._camera.preview = on

    def calibrate(self) -> bool:
        if self.camera_state != CAM_ON:
            return False
        calibration = self.analyzer.calibrate()
        if calibration is None:
            return False
        self.change_settings(calibration=calibration)
        return True

    def change_settings(self, **changes) -> None:
        for name, value in changes.items():
            setattr(self.settings, name, value)
        self.settings.save(self._settings_path)
        self.scheduler.interval_min = self.settings.interval_min
        self.scheduler.break_s = self.settings.break_s
        if 'camera_index' in changes:
            self._stop_camera()
        if {'camera_index', 'camera_enabled'} & changes.keys():
            self._apply_camera()
        if 'language' in changes:
            self.language_changed.emit()
        self.updated.emit()

    # Camera

    def _apply_camera(self) -> None:
        if not self.settings.camera_enabled or self.scheduler.paused:
            self._stop_camera()
            self.camera_state = CAM_OFF
            return
        if self._camera:
            return
        from irestrem.camera import camera_permission
        answer = camera_permission(self._permission_answered.emit)
        if answer == 'granted':
            self._start_camera()
        else:
            self.camera_state = CAM_DENIED if answer == 'denied' else CAM_STARTING

    @Slot(bool)
    def _on_permission(self, granted: bool) -> None:
        if granted:
            self._apply_camera()
        else:
            self.camera_state = CAM_DENIED
        self.updated.emit()

    def _start_camera(self) -> None:
        from irestrem.camera import CameraThread
        self.camera_state = CAM_STARTING
        self._camera = CameraThread(self.settings.camera_index, self)
        self._camera.preview = self._preview
        self._camera.sampled.connect(self.on_sample)
        self._camera.frame_ready.connect(self.frame_ready)
        self._camera.failed.connect(self._on_camera_failed)
        self._camera.start()

    def _stop_camera(self) -> None:
        if self._camera:
            camera, self._camera = self._camera, None
            camera.sampled.disconnect()
            camera.failed.disconnect()
            camera.stop()
            camera.deleteLater()
            self.analyzer.reading = Reading()

    @Slot(object)
    def on_sample(self, sample: FaceSample) -> None:
        self.camera_state = CAM_ON
        self._last_sample_at = self._clock()
        self.analyzer.add(sample)

    @Slot()
    def _on_camera_failed(self) -> None:
        self.camera_state = CAM_ERROR
        self.updated.emit()

    # Clock

    @Slot()
    def tick(self) -> None:
        now = self._clock()
        dt = now - self._last_tick
        self._last_tick = now
        if self.camera_state == CAM_ON and now - self._last_sample_at > STALE_S:
            self.camera_state = CAM_ERROR

        reading = self.reading
        measuring = self.camera_state == CAM_ON
        # Without a working camera the app falls back to a plain timer.
        present = reading.present if measuring else True
        was_break = self.scheduler.in_break

        if 0 < dt <= MAX_TICK_S and present and not was_break and not self.scheduler.paused:
            self._record(now, dt, reading)
        self._blinks_seen = self.analyzer.blinks.total

        event = self.scheduler.tick(dt, present, reading.distance)
        if event and was_break:
            self._break_over(event)
        elif event:
            self.history.add_break(now, event.kind, event.duration_s)
        if self.scheduler.due:
            self.start_break()
        self._check_hints(now, reading)
        self.updated.emit()

    def _record(self, now: float, dt: float, reading: Reading) -> None:
        amounts = {'screen_s': dt}
        if reading.distance_cm is not None:
            amounts['distance_sum'] = reading.distance_cm * dt
            amounts['distance_s'] = dt
            amounts['blink_s'] = dt
            amounts['blinks'] = self.analyzer.blinks.total - self._blinks_seen
        if reading.distance in (TOO_CLOSE, CLOSE):
            amounts['close_s'] = dt
        if reading.posture in (POSTURE_TILTED, POSTURE_SLOUCHED):
            amounts['bad_posture_s'] = dt
        self.history.add(now, **amounts)

    def _break_over(self, event: Optional[BreakEvent]) -> None:
        if event:
            self.history.add_break(self._clock(), event.kind, event.duration_s)
        self.break_ended.emit()
        self.updated.emit()

    def _check_hints(self, now: float, reading: Reading) -> None:
        active = {
            'hint_close': reading.distance == TOO_CLOSE,
            'hint_posture': reading.posture in (POSTURE_TILTED, POSTURE_SLOUCHED),
            'hint_blink': (reading.present and reading.blink_rate is not None
                           and reading.blink_rate < LOW_BLINK_RATE),
        }
        for name, on in active.items():
            if not on or self.scheduler.in_break:
                self._state_since.pop(name, None)
                continue
            since = self._state_since.setdefault(name, now)
            hold, repeat = HINTS[name]
            if (self.settings.hints and now - since >= hold
                    and now - self._hinted_at.get(name, float('-inf')) >= repeat
                    and now - self._last_hint_at >= HINT_GAP_S):
                self._hinted_at[name] = self._last_hint_at = now
                self.hint.emit(name)
