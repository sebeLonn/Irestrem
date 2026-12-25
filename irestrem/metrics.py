"""Turns raw face measurements into distance, blink and posture readings."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from statistics import median
from typing import Deque, Optional, Tuple

from irestrem.scheduler import CLOSE, FAR, GOOD, TOO_CLOSE


@dataclass
class FaceSample:
    """One analysed camera frame. Everything but `t` is None without a face."""
    t: float
    raw_distance: Optional[float] = None  # cm before calibration
    roll: Optional[float] = None          # head tilt to the side, degrees
    face_y: Optional[float] = None        # face centre, 0 top of frame, 1 bottom
    eye_closed: Optional[float] = None    # 0 open, 1 closed

    @property
    def has_face(self) -> bool:
        return self.raw_distance is not None


@dataclass
class Calibration:
    scale: float
    face_y: float
    roll: float


# MediaPipe assumes a wide camera. Typical Mac webcams are narrower, so faces
# look closer than they are until the user calibrates.
DEFAULT_SCALE = 1.6
CALIBRATION_CM = 60.0

TOO_CLOSE_CM, CLOSE_CM, FAR_CM = 40, 55, 80
HYSTERESIS_CM = 2.0


def distance_status(cm: float, previous: Optional[str] = None) -> str:
    """Classify a distance, holding the previous band near its edges."""
    def band(value: float) -> str:
        if value < TOO_CLOSE_CM:
            return TOO_CLOSE
        if value < CLOSE_CM:
            return CLOSE
        return GOOD if value < FAR_CM else FAR

    if previous in (band(cm - HYSTERESIS_CM), band(cm + HYSTERESIS_CM)):
        return previous
    return band(cm)


class BlinkCounter:
    """Counts blinks against the user's own open-eye level."""

    MIN_S, MAX_S = 0.03, 0.6   # longer closures are looking down or resting
    WINDOW_S = 60.0
    MIN_OBSERVED_S = 30.0
    MAX_GAP_S = 0.5

    def __init__(self) -> None:
        self.total = 0
        self._baseline: Optional[float] = None
        self._closed_since: Optional[float] = None
        self._last_t: Optional[float] = None
        self._observed = 0.0                       # seconds of visible face
        self._blinks: Deque[float] = deque()       # on the observed clock

    def add(self, t: float, eye_closed: Optional[float]) -> bool:
        """Feed one frame. Returns True when a blink just finished."""
        gap = t - self._last_t if self._last_t is not None else 0.0
        self._last_t = t
        if eye_closed is None:
            self._closed_since = None
            return False
        if 0 < gap <= self.MAX_GAP_S:
            self._observed += gap
        else:
            self._closed_since = None

        if self._baseline is None:
            self._baseline = min(eye_closed, 0.4)
        blinked = False
        if self._closed_since is None:
            if eye_closed > min(self._baseline + 0.3, 0.75):
                self._closed_since = t
            else:
                self._baseline += (eye_closed - self._baseline) * 0.03
        elif eye_closed < self._baseline + 0.18:
            blinked = self.MIN_S <= t - self._closed_since <= self.MAX_S
            self._closed_since = None
        elif t - self._closed_since > 3.0:
            # The eyes settled at a new level, for example after looking down.
            self._baseline = min(eye_closed, 0.6)
            self._closed_since = None

        if blinked:
            self.total += 1
            self._blinks.append(self._observed)
        while self._blinks and self._blinks[0] < self._observed - self.WINDOW_S:
            self._blinks.popleft()
        return blinked

    @property
    def rate(self) -> Optional[float]:
        """Blinks per minute over the last minute with a visible face."""
        if self._observed < self.MIN_OBSERVED_S:
            return None
        return len(self._blinks) * 60.0 / min(self._observed, self.WINDOW_S)


POSTURE_GOOD, POSTURE_TILTED, POSTURE_SLOUCHED = 'good', 'tilted', 'slouched'
TILT_DEG = 14.0
SLOUCH_DROP = 0.12   # share of the frame height the face has dropped


@dataclass
class Reading:
    present: bool = False
    distance_cm: Optional[float] = None
    distance: Optional[str] = None
    blink_rate: Optional[float] = None
    posture: Optional[str] = None


class Analyzer:
    """Smooths samples over a few seconds and produces the current Reading."""

    WINDOW_S = 2.0
    ABSENT_AFTER_S = 3.0   # ignore short detection dropouts

    def __init__(self, calibration: Optional[Calibration] = None) -> None:
        self.calibration = calibration
        self.blinks = BlinkCounter()
        self.reading = Reading()
        self._recent: Deque[FaceSample] = deque()
        self._last_face_t: Optional[float] = None

    def add(self, sample: FaceSample) -> Reading:
        self.blinks.add(sample.t, sample.eye_closed)
        if sample.has_face:
            self._recent.append(sample)
            self._last_face_t = sample.t
        while self._recent and self._recent[0].t < sample.t - self.WINDOW_S:
            self._recent.popleft()

        present = (self._last_face_t is not None
                   and sample.t - self._last_face_t < self.ABSENT_AFTER_S)
        if not present:
            self.reading = Reading(blink_rate=self.blinks.rate)
        elif self._recent:
            raw, face_y, roll = self._medians()
            cm = raw * (self.calibration.scale if self.calibration else DEFAULT_SCALE)
            self.reading = Reading(
                present=True,
                distance_cm=cm,
                distance=distance_status(cm, self.reading.distance),
                blink_rate=self.blinks.rate,
                posture=self._posture(face_y, roll),
            )
        return self.reading

    def calibrate(self) -> Optional[Calibration]:
        """Take the current pose as sitting upright at CALIBRATION_CM."""
        if len(self._recent) < 5:
            return None
        raw, face_y, roll = self._medians()
        self.calibration = Calibration(CALIBRATION_CM / raw, face_y, roll)
        return self.calibration

    def _medians(self) -> Tuple[float, float, float]:
        return (median(s.raw_distance for s in self._recent),
                median(s.face_y for s in self._recent),
                median(s.roll for s in self._recent))

    def _posture(self, face_y: float, roll: float) -> Optional[str]:
        base = self.calibration
        if abs(roll - (base.roll if base else 0.0)) > TILT_DEG:
            return POSTURE_TILTED
        if base is None:
            return None   # slouching needs a personal reference
        return POSTURE_SLOUCHED if face_y - base.face_y > SLOUCH_DROP else POSTURE_GOOD
