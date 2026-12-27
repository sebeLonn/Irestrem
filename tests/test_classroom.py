"""Classroom demo: rules in core.py, and the real HTTP server on a free port."""

import json
import shutil
import socket
import subprocess
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from classroom.core import KEEP_ENDED_S, MAX_CLASS_S, Classroom, ClassroomError
from classroom.server import Server

PASSWORD = 'test-password'


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def room(clock):
    return Classroom(clock)


@pytest.fixture
def code(room):
    return room.create('9-B')['code']


def report_for(room, clock, token, state, seconds, step=3):
    for _ in range(0, seconds, step):
        clock.now += step
        answer = room.report(token, state)
    return answer


# ── Rules ────────────────────────────────────────────────────────────────────

def test_same_name_keeps_two_records(room, code):
    first = room.join(code, 'Ali', True)
    second = room.join(code, ' ali ', True)
    room.report(first['token'], 'looking')
    room.report(second['token'], 'absent')
    seen = {s['name']: s['state'] for s in room.view(code)['students']}
    assert seen == {'Ali': 'looking', 'ali (2)': 'absent'}


def test_joining_needs_consent(room, code):
    for consent in (None, False, 'yes', 1):
        with pytest.raises(ClassroomError, match='consent_required'):
            room.join(code, 'Ali', consent)
    assert room.view(code)['students'] == []


def test_code_is_forgiving_about_case_and_spaces(room, code):
    assert room.join(f' {code[:3].lower()} {code[3:]}', 'Ali', True)['title'] == '9-B'


def test_time_counts_towards_the_state_it_was_spent_in(room, clock, code):
    token = room.join(code, 'Ali', True)['token']
    room.report(token, 'looking')
    report_for(room, clock, token, 'looking', 30)
    room.report(token, 'away')
    you = report_for(room, clock, token, 'away', 30)['you']
    assert you['score'] == 50
    assert you['since_s'] == 30
    assert you['minutes'][0] == room.view(code)['timeline'][0]


def test_paused_time_is_not_held_against_a_student(room, clock, code):
    token = room.join(code, 'Ali', True)['token']
    room.report(token, 'looking')
    report_for(room, clock, token, 'looking', 21)
    room.report(token, 'paused')
    you = report_for(room, clock, token, 'paused', 30)['you']
    assert (you['state'], you['score']) == ('paused', 100)


def test_silent_student_is_offline_and_the_gap_is_not_measured(room, clock, code):
    token = room.join(code, 'Ali', True)['token']
    room.report(token, 'looking')
    clock.now += 40
    student = room.view(code)['students'][0]
    assert (student['state'], student['since_s'], student['score']) == ('offline', 40, None)
    assert room.report(token, 'looking')['you']['minutes'] == {}


def test_leaving_deletes_the_record(room, code):
    token = room.join(code, 'Ali', True)['token']
    room.leave(token)
    assert room.view(code)['students'] == []
    with pytest.raises(ClassroomError, match='not_joined'):
        room.report(token, 'looking')


def test_removed_student_cannot_report(room, code):
    joined = room.join(code, 'Ali', True)
    room.remove_student(code, joined['you']['id'])
    with pytest.raises(ClassroomError, match='not_joined'):
        room.report(joined['token'], 'looking')


def test_ended_class_freezes_and_is_deleted_within_the_hour(room, clock, code):
    token = room.join(code, 'Ali', True)['token']
    room.report(token, 'looking')
    room.end(code)
    clock.now += KEEP_ENDED_S - 1
    room.purge()
    view = room.view(code)
    assert view['ended'] and view['elapsed_s'] == 0
    assert view['students'][0]['state'] == 'looking'
    with pytest.raises(ClassroomError, match='class_ended'):
        room.report(token, 'looking')
    with pytest.raises(ClassroomError, match='class_not_found'):
        room.join(code, 'Veli', True)
    clock.now += 2
    room.purge()
    assert room.list() == []
    with pytest.raises(ClassroomError, match='not_joined'):
        room.report(token, 'looking')


def test_forgotten_class_ends_by_itself(room, clock, code):
    clock.now += MAX_CLASS_S + 1
    assert room.list()[0]['ended']


# ── HTTP ─────────────────────────────────────────────────────────────────────

@pytest.fixture(scope='module')
def server():
    server = Server(('127.0.0.1', 0), PASSWORD)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def call(server, method, path, body=None, **headers):
    data = None if method == 'GET' else json.dumps(body or {}).encode()
    if data is not None:
        headers.setdefault('Content-Type', 'application/json')
    request = urllib.request.Request(f'http://127.0.0.1:{server.server_port}{path}',
                                     data, headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=5) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


@pytest.fixture(scope='module')
def cookie(server):
    status, _, headers = call(server, 'POST', '/api/login', {'password': PASSWORD})
    assert status == 200
    assert 'HttpOnly' in headers['Set-Cookie'] and 'SameSite=Strict' in headers['Set-Cookie']
    return headers['Set-Cookie'].split(';')[0]


def new_class(server, cookie):
    status, body, _ = call(server, 'POST', '/api/classes', {'title': 'Fizik'}, Cookie=cookie)
    assert status == 201
    return json.loads(body)['code']


def test_teacher_api_is_closed_without_sign_in(server, cookie):
    code = new_class(server, cookie)
    for method, path in [('GET', '/api/classes'), ('POST', '/api/classes'),
                         ('GET', f'/api/classes/{code}'), ('DELETE', f'/api/classes/{code}'),
                         ('POST', f'/api/classes/{code}/end'),
                         ('DELETE', f'/api/classes/{code}/students/ab')]:
        assert call(server, method, path)[0] == 401
        assert call(server, method, path, Cookie='classroom_session=guess')[0] == 401
    assert call(server, 'GET', f'/api/classes/{code}', Cookie=cookie)[0] == 200


def test_student_token_opens_no_teacher_page(server, cookie):
    code = new_class(server, cookie)
    token = json.loads(call(server, 'POST', '/api/join',
                            {'code': code, 'name': 'Ali', 'consent': True})[1])['token']
    bearer = {'Authorization': f'Bearer {token}'}
    assert call(server, 'POST', '/api/state', {'state': 'looking'}, **bearer)[0] == 200
    assert call(server, 'GET', f'/api/classes/{code}', **bearer)[0] == 401
    assert call(server, 'POST', '/api/state', {'state': 'looking'})[0] == 401


def test_wrong_password(server):
    assert call(server, 'POST', '/api/login', {'password': 'nope'})[0] == 403


def test_logout_ends_the_session(server):
    cookie = call(server, 'POST', '/api/login', {'password': PASSWORD})[2]['Set-Cookie'].split(';')[0]
    assert call(server, 'POST', '/api/logout', Cookie=cookie)[0] == 200
    assert call(server, 'GET', '/api/classes', Cookie=cookie)[0] == 401


def test_cookie_is_secure_behind_https(server):
    headers = call(server, 'POST', '/api/login', {'password': PASSWORD}, **{'X-Forwarded-Proto': 'https'})[2]
    assert 'Secure' in headers['Set-Cookie']


@pytest.mark.parametrize('data, kind, expected', [
    (b'x' * 5000, 'application/json', 413),
    (b'{', 'application/json', 400),
    (b'[1]', 'application/json', 400),
    (b'{}', 'text/plain', 415),       # what a cross-site form can send
])
def test_bad_bodies_are_refused(server, data, kind, expected):
    request = urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/login', data,
                                     {'Content-Type': kind})
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(request, timeout=5)
    assert error.value.code == expected


def test_silent_connections_do_not_block_others(server):
    silent = [socket.create_connection(('127.0.0.1', server.server_port)) for _ in range(20)]
    try:
        assert call(server, 'GET', '/healthz')[0] == 200
    finally:
        for s in silent:
            s.close()


def test_pages_and_face_model_are_served(server):
    for path in ('/', '/teacher', '/static/ui.css', '/static/frames.js', '/static/face_landmarker.task',
                 '/static/vendor/mediapipe/vision_wasm_internal.wasm'):
        status, body, headers = call(server, 'GET', path)
        assert status == 200 and body
    # Keeps MediaPipe's usage metrics, and everything else, on this server.
    assert "connect-src 'self'" in headers['Content-Security-Policy']


def test_only_listed_files_are_served(server):
    for path in ('/static/../server.py', '/static/%2e%2e/server.py', '/classroom/server.py', '/static/'):
        assert call(server, 'GET', path)[0] == 404


@pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
def test_browser_measurement_logic():
    script = Path(__file__).parent / 'attention.test.mjs'
    done = subprocess.run(['node', '--test', script], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stdout
