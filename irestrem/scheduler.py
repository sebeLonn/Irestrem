"""Break scheduling.

Eye load is a number from 0 (rested) to 1 (break due). Each second at the
screen adds 1 / interval, where the interval depends on how close the user sits.
A short lean forward therefore adds only a little load, and time away adds none.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

TOO_CLOSE, CLOSE, GOOD, FAR = 'too_close', 'close', 'good', 'far'

# How quickly eyes tire at each distance, relative to a good distance.
INTERVAL_FACTORS = {TOO_CLOSE: 0.4, CLOSE: 0.6, GOOD: 1.0, FAR: 1.25}

NATURAL_REST_S = 60.0   # this long away from the screen counts as a break
MAX_TICK_S = 5.0        # a longer gap means the computer slept
SMOOTHING_S = 60.0      # how slowly the displayed remaining time follows distance


@dataclass
class BreakEvent:
    kind: str           # 'done' | 'skipped' | 'natural'
    duration_s: float


class BreakScheduler:
    def __init__(self, interval_min: float = 20, break_s: float = 20) -> None:
        self.interval_min = interval_min
        self.break_s = break_s
        self.load = 0.0
        self.paused = False
        self.away_s = 0.0
        self.break_elapsed: Optional[float] = None
        self._snooze_s = 0.0
        self._factor = 1.0

    @property
    def in_break(self) -> bool:
        return self.break_elapsed is not None

    @property
    def break_remaining(self) -> float:
        return max(0.0, self.break_s - (self.break_elapsed or 0.0))

    @property
    def remaining_s(self) -> float:
        """Estimated seconds until the next break at the current distance."""
        due_in = max(0.0, 1.0 - self.load) * self.interval_min * 60 * self._factor
        return max(due_in, self._snooze_s)

    @property
    def due(self) -> bool:
        return (not self.in_break and not self.paused
                and self.load >= 1.0 and self._snooze_s <= 0)

    def tick(self, dt: float, present: bool,
             distance_status: Optional[str] = None) -> Optional[BreakEvent]:
        """Advance by dt seconds. Returns an event when a break ends by itself."""
        if dt <= 0:
            return None
        if self.in_break:
            self.break_elapsed += dt
            return self.finish_break() if self.break_remaining <= 0 else None
        if self.paused:
            return None
        if dt > MAX_TICK_S:
            present = False

        if not present:
            rested_before = self.away_s >= NATURAL_REST_S
            self.away_s += dt
            if self.away_s >= NATURAL_REST_S and not rested_before:
                worth_recording = self.load >= 0.25
                self._rest()
                if worth_recording:
                    return BreakEvent('natural', self.away_s)
            return None

        self.away_s = 0.0
        factor = INTERVAL_FACTORS.get(distance_status, 1.0)
        self.load = min(1.0, self.load + dt / (self.interval_min * 60 * factor))
        self._factor += (factor - self._factor) * min(1.0, dt / SMOOTHING_S)
        self._snooze_s = max(0.0, self._snooze_s - dt)
        return None

    def start_break(self) -> None:
        if not self.in_break:
            self.break_elapsed = 0.0

    def finish_break(self) -> Optional[BreakEvent]:
        return self._end('done')

    def skip_break(self) -> Optional[BreakEvent]:
        return self._end('skipped')

    def snooze(self, minutes: float = 5) -> None:
        self.break_elapsed = None
        self.load = 1.0
        self._snooze_s = minutes * 60

    def _end(self, kind: str) -> Optional[BreakEvent]:
        if not self.in_break:
            return None
        event = BreakEvent(kind, min(self.break_elapsed, self.break_s))
        self._rest()
        return event

    def _rest(self) -> None:
        self.load = 0.0
        self.break_elapsed = None
        self._snooze_s = 0.0
