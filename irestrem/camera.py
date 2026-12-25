"""Background camera reading and analysis."""

from __future__ import annotations

import logging
import os
import threading
import time

os.environ.setdefault('OPENCV_AVFOUNDATION_SKIP_AUTH', '1')

import cv2
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from irestrem.vision import FaceAnalyzer

log = logging.getLogger(__name__)

ANALYSIS_INTERVAL_S = 1 / 16     # fast enough to catch blinks
IDLE_INTERVAL_S = 0.4            # while nobody is in view
IDLE_AFTER_S = 10.0
RETRY_S = 5.0


def camera_permission(on_answer) -> str:
    """Return 'granted', 'denied' or 'asking'. on_answer runs on another thread."""
    try:
        from AVFoundation import AVCaptureDevice, AVMediaTypeVideo
    except ImportError:
        return 'granted'
    status = AVCaptureDevice.authorizationStatusForMediaType_(AVMediaTypeVideo)
    if status == 3:
        return 'granted'
    if status == 0:
        def answered(granted) -> None:
            # macOS expects no return value here. Returning one, as a lambda
            # around Signal.emit does, aborts the whole app.
            on_answer(bool(granted))

        AVCaptureDevice.requestAccessForMediaType_completionHandler_(
            AVMediaTypeVideo, answered)
        return 'asking'
    return 'denied'


class CameraThread(QThread):
    sampled = Signal(object)        # FaceSample
    frame_ready = Signal(QImage)    # only while preview is on
    failed = Signal()

    def __init__(self, index: int = 0, parent=None) -> None:
        super().__init__(parent)
        self.index = index
        self.preview = False
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()
        self.wait(8000)

    def run(self) -> None:
        try:
            analyzer = FaceAnalyzer()
        except Exception:
            log.exception('Face model could not be loaded')
            self.failed.emit()
            return
        try:
            while not self._stop.is_set():
                self._read_until_failure(analyzer)
                if not self._stop.is_set():
                    self.failed.emit()
                    self._stop.wait(RETRY_S)
        finally:
            analyzer.close()

    def _read_until_failure(self, analyzer: FaceAnalyzer) -> None:
        capture = cv2.VideoCapture(self.index)
        try:
            if not capture.isOpened():
                return
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            failures = 0
            last_analysis = 0.0
            last_face = time.monotonic()
            while not self._stop.is_set():
                ok, frame = capture.read()
                if not ok:
                    failures += 1
                    if failures > 20:
                        return
                    self._stop.wait(0.05)
                    continue
                failures = 0
                now = time.monotonic()
                idle = now - last_face > IDLE_AFTER_S and not self.preview
                if now - last_analysis < (IDLE_INTERVAL_S if idle else ANALYSIS_INTERVAL_S) * 0.9:
                    continue
                last_analysis = now
                sample = analyzer.analyze(frame, now)
                if sample.has_face:
                    last_face = now
                self.sampled.emit(sample)
                if self.preview:
                    self.frame_ready.emit(_to_image(frame))
        except Exception:
            log.exception('Camera reading stopped')
        finally:
            capture.release()


def _to_image(frame) -> QImage:
    mirrored = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
    height, width = mirrored.shape[:2]
    return QImage(mirrored.data, width, height, 3 * width, QImage.Format_RGB888).copy()
