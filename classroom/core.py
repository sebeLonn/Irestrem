"""Classes, students and attention numbers. Everything lives in memory only."""

from __future__ import annotations

import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Deque, Dict, List, Optional, Tuple

LOOKING, AWAY, ABSENT = 'looking', 'away', 'absent'
PAUSED, UNKNOWN, OFFLINE = 'paused', 'unknown', 'offline'
MEASURED = (LOOKING, AWAY, ABSENT)
REPORTED = MEASURED + (PAUSED, UNKNOWN)   # what a student page may send

OFFLINE_AFTER_S = 10.0
MAX_GAP_S = 6.0            # longer silences are not counted as measured time
SCORE_WINDOW_S = 60.0
SCORE_MIN_S = 10.0
KEEP_ENDED_S = 3600.0
MAX_CLASS_S = 8 * 3600.0
MAX_STUDENTS, MAX_CLASSES = 200, 20
MAX_NAME, MAX_TITLE = 40, 60

# No 0/O, 1/I/L: codes get read aloud and typed by hand.
CODE_ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
CODE_LENGTH = 6


class ClassroomError(Exception):
    """A request that cannot be done. `key` is translated by the web pages."""

    def __init__(self, status: int, key: str) -> None:
        super().__init__(key)
        self.status, self.key = status, key


def random_code(length: int = CODE_LENGTH) -> str:
    return ''.join(secrets.choice(CODE_ALPHABET) for _ in range(length))


def clean_text(value: object, limit: int) -> str:
    if not isinstance(value, str):
        return ''
    printable = ''.join(c if c.isprintable() else ' ' for c in value)
    return ' '.join(printable.split())[:limit].strip()


@dataclass
class Student:
    id: str
    token: str
    name: str
    joined: float
    last_seen: float
    state: str = PAUSED
    since: float = 0.0
    minutes: Dict[int, List[float]] = field(default_factory=dict)  # [looking, measured]
    recent: Deque[Tuple[float, float, bool]] = field(default_factory=deque)

    def report(self, state: str, now: float, started: float) -> None:
        """Count the time since the last report towards the state it began in."""
        gap = now - self.last_seen
        if self.state in MEASURED and 0 < gap <= MAX_GAP_S:
            looking = self.state == LOOKING
            minute = self.minutes.setdefault(int((now - started) // 60), [0.0, 0.0])
            minute[0] += gap if looking else 0.0
            minute[1] += gap
            self.recent.append((now, gap, looking))
        if state != self.state or gap > OFFLINE_AFTER_S:
            self.state, self.since = state, now
        self.last_seen = now

    def view(self, now: float) -> dict:
        while self.recent and self.recent[0][0] < now - SCORE_WINDOW_S:
            self.recent.popleft()
        measured = sum(gap for _, gap, _ in self.recent)
        looking = sum(gap for _, gap, look in self.recent if look)
        offline = now - self.last_seen > OFFLINE_AFTER_S
        return {
            'id': self.id,
            'name': self.name,
            'state': OFFLINE if offline else self.state,
            'since_s': round(now - (self.last_seen if offline else self.since)),
            'score': round(100 * looking / measured) if measured >= SCORE_MIN_S else None,
            'minutes': {m: round(100 * a / b) for m, (a, b) in self.minutes.items() if b >= 5},
        }


@dataclass
class Class:
    code: str
    title: str
    started: float
    ended: Optional[float] = None
    students: Dict[str, Student] = field(default_factory=dict)

    def free_name(self, name: str) -> str:
        """Two students called Ali become 'Ali' and 'Ali (2)'."""
        taken = {s.name.casefold() for s in self.students.values()}
        candidate, n = name, 2
        while candidate.casefold() in taken:
            candidate, n = f'{name} ({n})', n + 1
        return candidate

    def summary(self, now: float) -> dict:
        return {
            'code': self.code,
            'title': self.title,
            'elapsed_s': round((self.ended or now) - self.started),
            'ended': self.ended is not None,
            'student_count': len(self.students),
        }

    def view(self, now: float) -> dict:
        moment = self.ended or now
        totals: Dict[int, List[float]] = {}
        for student in self.students.values():
            for minute, (looking, measured) in student.minutes.items():
                total = totals.setdefault(minute, [0.0, 0.0])
                total[0] += looking
                total[1] += measured
        return {
            **self.summary(now),
            'students': [s.view(moment) for s in self.students.values()],
            'timeline': {m: round(100 * a / b) for m, (a, b) in sorted(totals.items()) if b >= 5},
        }


class Classroom:
    """All classes on this server. Safe to call from several threads."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.RLock()
        self._classes: Dict[str, Class] = {}
        self._tokens: Dict[str, Tuple[Class, Student]] = {}

    # ── Teacher ──────────────────────────────────────────────────────────────

    def create(self, title: object) -> dict:
        name = clean_text(title, MAX_TITLE)
        if not name:
            raise ClassroomError(400, 'title_required')
        with self._lock:
            self.purge()
            if len(self._classes) >= MAX_CLASSES:
                raise ClassroomError(409, 'too_many_classes')
            code = random_code()
            while code in self._classes:
                code = random_code()
            self._classes[code] = Class(code, name, self._clock())
            return self._classes[code].summary(self._clock())

    def list(self) -> List[dict]:
        with self._lock:
            self.purge()
            return [c.summary(self._clock()) for c in self._classes.values()]

    def view(self, code: str) -> dict:
        with self._lock:
            return self._get(code).view(self._clock())

    def end(self, code: str) -> dict:
        with self._lock:
            found = self._get(code)
            if found.ended is None:
                found.ended = self._clock()
            return found.view(self._clock())

    def delete(self, code: str) -> None:
        with self._lock:
            for student in self._get(code).students.values():
                self._tokens.pop(student.token, None)
            del self._classes[code]

    def remove_student(self, code: str, student_id: str) -> None:
        with self._lock:
            student = self._get(code).students.pop(student_id, None)
            if student is None:
                raise ClassroomError(404, 'student_not_found')
            self._tokens.pop(student.token, None)

    # ── Student ──────────────────────────────────────────────────────────────

    def join(self, code: object, name: object, consent: object) -> dict:
        if consent is not True:
            raise ClassroomError(400, 'consent_required')
        label = clean_text(name, MAX_NAME)
        if not label:
            raise ClassroomError(400, 'name_required')
        with self._lock:
            self.purge()
            found = self._classes.get(clean_text(code, 20).upper().replace(' ', ''))
            if found is None or found.ended is not None:
                raise ClassroomError(404, 'class_not_found')
            if len(found.students) >= MAX_STUDENTS:
                raise ClassroomError(409, 'class_full')
            now = self._clock()
            student = Student(secrets.token_hex(8), secrets.token_urlsafe(32),
                              found.free_name(label), now, now, since=now)
            found.students[student.id] = student
            self._tokens[student.token] = (found, student)
            return {'token': student.token, **self._for_student(found, student, now)}

    def report(self, token: str, state: object) -> dict:
        """Returns exactly what the teacher sees about this student."""
        if state not in REPORTED:
            raise ClassroomError(400, 'bad_state')
        with self._lock:
            found, student = self._student(token)
            if found.ended is not None:
                raise ClassroomError(410, 'class_ended')
            now = self._clock()
            student.report(str(state), now, found.started)
            return self._for_student(found, student, now)

    def leave(self, token: str) -> None:
        """Leaving withdraws consent, so the student's record goes too."""
        with self._lock:
            found, student = self._student(token)
            found.students.pop(student.id, None)
            del self._tokens[token]

    # ── Internal ─────────────────────────────────────────────────────────────

    def purge(self) -> None:
        """End forgotten classes and delete finished ones."""
        with self._lock:
            now = self._clock()
            for code, found in list(self._classes.items()):
                if found.ended is None and now - found.started > MAX_CLASS_S:
                    found.ended = now
                elif found.ended is not None and now - found.ended > KEEP_ENDED_S:
                    self.delete(code)

    def _get(self, code: str) -> Class:
        found = self._classes.get(code)
        if found is None:
            raise ClassroomError(404, 'class_not_found')
        return found

    @staticmethod
    def _for_student(found: Class, student: Student, now: float) -> dict:
        return {'title': found.title, 'elapsed_s': round(now - found.started),
                'you': student.view(now)}

    def _student(self, token: str) -> Tuple[Class, Student]:
        found = self._tokens.get(token)
        if found is None:
            raise ClassroomError(401, 'not_joined')
        return found
