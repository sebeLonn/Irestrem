"""
Integration tests for teacher/attention_server.py.

A real HTTPServer is started on a random port in a background thread for each
test session; all requests are made with stdlib urllib (no extra deps).
"""

import sys
import os
import json
import time
import threading
import urllib.request
import urllib.error
import pytest

# ── bootstrap: add teacher/ to sys.path and import server internals ──────────

TEACHER_DIR = os.path.join(os.path.dirname(__file__), '..', 'teacher')
sys.path.insert(0, TEACHER_DIR)

# Import the module; reset global state before each test via the /clear endpoint
import attention_server as _srv
from attention_server import _Handler
from http.server import HTTPServer


# ── shared server fixture (session-scoped) ───────────────────────────────────

@pytest.fixture(scope='session')
def server_url():
    """Start the server once for all tests; return its base URL."""
    httpd = HTTPServer(('127.0.0.1', 0), _Handler)
    port  = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    yield f'http://127.0.0.1:{port}'
    httpd.shutdown()


@pytest.fixture(autouse=True)
def clear_students(server_url):
    """Reset server state before every test."""
    _get(server_url, '/clear')


# ── helpers ──────────────────────────────────────────────────────────────────

def _get(base, path):
    with urllib.request.urlopen(base + path) as r:
        return r.status, json.loads(r.read()), dict(r.headers)


def _post(base, path, payload):
    data = json.dumps(payload).encode()
    req  = urllib.request.Request(
        base + path,
        data=data,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read()), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), dict(e.headers)


def _post_student(base, name='Alice', status='present', score=0.9, away=0.0):
    return _post(base, '/update', {
        'name': name, 'status': status,
        'attention_score': score, 'away_duration_s': away,
    })


# ── POST /update ─────────────────────────────────────────────────────────────

def test_post_update_valid(server_url):
    code, body, _ = _post_student(server_url)
    assert code == 200
    assert body == {'ok': True}


def test_post_update_stores_student(server_url):
    _post_student(server_url, name='Bob', status='present', score=0.8)
    _, students, _ = _get(server_url, '/students')
    names = [s['name'] for s in students]
    assert 'Bob' in names


def test_post_update_stores_all_fields(server_url):
    _post_student(server_url, name='Carol', status='looking_away', score=0.4, away=5.0)
    _, students, _ = _get(server_url, '/students')
    carol = next(s for s in students if s['name'] == 'Carol')
    assert carol['status'] == 'looking_away'
    assert carol['attention_score'] == pytest.approx(0.4)
    assert carol['away_duration_s'] == pytest.approx(5.0)


def test_post_update_empty_name_returns_400(server_url):
    code, body, _ = _post(server_url, '/update', {'name': '', 'status': 'present'})
    assert code == 400
    assert 'error' in body


def test_post_update_missing_name_defaults_unknown(server_url):
    # 'name' not in payload → defaults to 'Unknown' (non-empty, so 200)
    code, body, _ = _post(server_url, '/update', {'status': 'present'})
    assert code == 200


def test_post_unknown_path_returns_404(server_url):
    code, _, _ = _post(server_url, '/nonexistent', {})
    assert code == 404


# ── GET /students ─────────────────────────────────────────────────────────────

def test_get_students_empty(server_url):
    _, students, _ = _get(server_url, '/students')
    assert students == []


def test_get_students_returns_list(server_url):
    _post_student(server_url, 'Dave')
    _, students, _ = _get(server_url, '/students')
    assert isinstance(students, list)
    assert len(students) == 1


def test_get_students_timeout_marks_absent(server_url):
    """Students silent > STUDENT_TIMEOUT_S (10 s) should be marked absent."""
    _post_student(server_url, name='Eve', status='present')
    with pytest.MonkeyPatch().context() as mp:
        # Advance last_seen by patching time inside attention_server
        original_time = time.time()
        mp.setattr(_srv, 'time', type('T', (), {
            'time': staticmethod(lambda: original_time + 15)
        })())
        _, students, _ = _get(server_url, '/students')
    eve = next(s for s in students if s['name'] == 'Eve')
    assert eve['status'] == 'absent'


# ── GET /status ───────────────────────────────────────────────────────────────

def test_get_status_keys(server_url):
    _, body, _ = _get(server_url, '/status')
    assert 'students' in body
    assert 'uptime_s' in body


def test_get_status_student_count(server_url):
    _post_student(server_url, 'Frank')
    _post_student(server_url, 'Grace')
    _, body, _ = _get(server_url, '/status')
    assert body['students'] == 2


def test_get_status_uptime_positive(server_url):
    _, body, _ = _get(server_url, '/status')
    assert body['uptime_s'] >= 0


# ── GET /clear ────────────────────────────────────────────────────────────────

def test_clear_removes_all_students(server_url):
    _post_student(server_url, 'Hank')
    _post_student(server_url, 'Ivy')
    code, body, _ = _get(server_url, '/clear')
    assert code == 200
    assert body == {'ok': True}
    _, students, _ = _get(server_url, '/students')
    assert students == []


# ── GET unknown path ──────────────────────────────────────────────────────────

def test_get_unknown_returns_404(server_url):
    try:
        _get(server_url, '/bogus')
        pytest.fail('Expected 404')
    except urllib.error.HTTPError as e:
        assert e.code == 404


# ── CORS headers ──────────────────────────────────────────────────────────────

def test_cors_header_on_get_students(server_url):
    _, _, headers = _get(server_url, '/students')
    assert headers.get('Access-Control-Allow-Origin') == '*'


def test_cors_header_on_post_update(server_url):
    _, _, headers = _post_student(server_url)
    assert headers.get('Access-Control-Allow-Origin') == '*'


def test_cors_header_on_status(server_url):
    _, _, headers = _get(server_url, '/status')
    assert headers.get('Access-Control-Allow-Origin') == '*'
