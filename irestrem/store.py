"""Settings (JSON) and history (SQLite) in the user's Application Support folder.

Only numbers are stored. No image ever reaches the disk.
"""

from __future__ import annotations

import datetime as dt
import json
import locale
import os
import sqlite3
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import List, Optional

from irestrem.metrics import Calibration

DATA_DIR = Path.home() / 'Library' / 'Application Support' / 'Irestrem'


def _system_language() -> str:
    try:
        from Foundation import NSLocale
        code = str(NSLocale.preferredLanguages()[0])
    except Exception:
        code = locale.getlocale()[0] or ''
    return 'tr' if code.lower().startswith('tr') else 'en'


@dataclass
class Settings:
    language: str = ''
    interval_min: int = 20
    break_s: int = 20
    camera_enabled: bool = True
    camera_index: int = 0
    sound: bool = True
    hints: bool = True
    calibration: Optional[Calibration] = None

    LIMITS = {'interval_min': (5, 60), 'break_s': (10, 120), 'camera_index': (0, 9)}

    @classmethod
    def load(cls, path: Path) -> 'Settings':
        settings = cls(language=_system_language())
        try:
            data = json.loads(path.read_text('utf-8'))
        except (OSError, ValueError):
            return settings
        if not isinstance(data, dict):
            return settings
        for field in fields(cls):
            value = data.get(field.name)
            if field.name == 'calibration':
                try:
                    numbers = {k: float(value[k]) for k in ('scale', 'face_y', 'roll')}
                except (TypeError, KeyError, ValueError):
                    continue
                if 0.2 < numbers['scale'] < 10:
                    settings.calibration = Calibration(**numbers)
            elif type(value) is type(getattr(settings, field.name)):
                if field.name in cls.LIMITS:
                    low, high = cls.LIMITS[field.name]
                    value = min(max(value, low), high)
                setattr(settings, field.name, value)
        if settings.language not in ('tr', 'en'):
            settings.language = _system_language()
        return settings

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(asdict(self), indent=2), 'utf-8')
        os.replace(temporary, path)


@dataclass
class DaySummary:
    day: dt.date
    screen_s: float = 0.0
    close_s: float = 0.0
    bad_posture_s: float = 0.0
    avg_distance: Optional[float] = None
    blink_rate: Optional[float] = None
    breaks: int = 0
    skipped: int = 0


class History:
    """One row per minute at the screen, plus one row per break."""

    COLUMNS = ('screen_s', 'close_s', 'bad_posture_s', 'distance_sum',
               'distance_s', 'blinks', 'blink_s')

    def __init__(self, path) -> None:
        if path != ':memory:':
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(path))
        columns = ', '.join(f'{c} REAL NOT NULL DEFAULT 0' for c in self.COLUMNS)
        with self._db:
            self._db.execute(
                f'CREATE TABLE IF NOT EXISTS minutes (minute INTEGER PRIMARY KEY, {columns})')
            self._db.execute(
                'CREATE TABLE IF NOT EXISTS breaks (at REAL NOT NULL, '
                'kind TEXT NOT NULL, duration_s REAL NOT NULL)')
        self._pending = dict.fromkeys(self.COLUMNS, 0.0)
        self._minute: Optional[int] = None

    def add(self, now: float, **amounts: float) -> None:
        minute = int(now // 60)
        if self._minute is not None and minute != self._minute:
            self.flush()
        self._minute = minute
        for name, amount in amounts.items():
            self._pending[name] += amount

    def flush(self) -> None:
        if self._minute is not None and any(self._pending.values()):
            names = ', '.join(self.COLUMNS)
            marks = ', '.join('?' * (len(self.COLUMNS) + 1))
            updates = ', '.join(f'{c} = {c} + excluded.{c}' for c in self.COLUMNS)
            with self._db:
                self._db.execute(
                    f'INSERT INTO minutes (minute, {names}) VALUES ({marks}) '
                    f'ON CONFLICT(minute) DO UPDATE SET {updates}',
                    (self._minute, *self._pending.values()))
        self._pending = dict.fromkeys(self.COLUMNS, 0.0)

    def add_break(self, now: float, kind: str, duration_s: float) -> None:
        with self._db:
            self._db.execute('INSERT INTO breaks VALUES (?, ?, ?)', (now, kind, duration_s))

    def day(self, day: dt.date) -> DaySummary:
        self.flush()
        start = dt.datetime.combine(day, dt.time()).timestamp()
        end = dt.datetime.combine(day + dt.timedelta(days=1), dt.time()).timestamp()
        sums = self._db.execute(
            f"SELECT {', '.join(f'COALESCE(SUM({c}), 0)' for c in self.COLUMNS)} "
            'FROM minutes WHERE minute >= ? AND minute < ?',
            (start // 60, end // 60)).fetchone()
        row = dict(zip(self.COLUMNS, sums))
        kinds = dict(self._db.execute(
            'SELECT kind, COUNT(*) FROM breaks WHERE at >= ? AND at < ? GROUP BY kind',
            (start, end)).fetchall())
        return DaySummary(
            day=day,
            screen_s=row['screen_s'],
            close_s=row['close_s'],
            bad_posture_s=row['bad_posture_s'],
            avg_distance=row['distance_sum'] / row['distance_s'] if row['distance_s'] else None,
            blink_rate=row['blinks'] * 60 / row['blink_s'] if row['blink_s'] >= 60 else None,
            breaks=kinds.get('done', 0) + kinds.get('natural', 0),
            skipped=kinds.get('skipped', 0),
        )

    def last_days(self, count: int, today: Optional[dt.date] = None) -> List[DaySummary]:
        today = today or dt.date.today()
        return [self.day(today - dt.timedelta(days=i)) for i in reversed(range(count))]

    def clear(self) -> None:
        self._pending = dict.fromkeys(self.COLUMNS, 0.0)
        with self._db:
            self._db.execute('DELETE FROM minutes')
            self._db.execute('DELETE FROM breaks')

    def close(self) -> None:
        self.flush()
        self._db.close()
