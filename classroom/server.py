"""HTTP server for the classroom demo. Python standard library only."""

from __future__ import annotations

import gzip
import hmac
import json
import re
import secrets
import socket
import threading
import time
from functools import lru_cache
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, Optional, Tuple
from urllib.parse import urlsplit

from classroom.core import Classroom, ClassroomError

WEB = Path(__file__).parent / 'web'
MODEL = Path(__file__).parent.parent / 'irestrem' / 'assets' / 'face_landmarker.task'

TYPES = {
    '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
    '.svg': 'image/svg+xml', '.wasm': 'application/wasm', '.task': 'application/octet-stream',
}
PAGES = {'/': WEB / 'student.html', '/teacher': WEB / 'teacher.html'}

MAX_BODY = 4096
MAX_CONNECTIONS = 256
IDLE_TIMEOUT_S = 15
SESSION_S = 12 * 3600
COOKIE = 'classroom_session'

# connect-src 'self' matters: MediaPipe tries to send usage metrics to Google,
# and this makes the browser refuse.
SECURITY_HEADERS = {
    'Content-Security-Policy':
        "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; "
        "img-src 'self'; connect-src 'self'; worker-src 'self'; media-src 'self'; "
        "form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
    'Permissions-Policy': 'camera=(self), microphone=(), geolocation=()',
    'Referrer-Policy': 'no-referrer',
    'X-Content-Type-Options': 'nosniff',
}


def static_files() -> Dict[str, Path]:
    """Every servable path, listed up front so a request can never pick a file."""
    files = {f'/static/{p.relative_to(WEB).as_posix()}': p
             for p in WEB.rglob('*') if p.is_file() and p.suffix in TYPES}
    files['/static/face_landmarker.task'] = MODEL
    return {**files, **PAGES}


@lru_cache(maxsize=64)
def load(path: Path, mtime: float) -> Tuple[bytes, bytes, str]:
    raw = path.read_bytes()
    packed = raw if path.suffix == '.task' else gzip.compress(raw, 6)
    return raw, packed, f'"{secrets.token_hex(8)}"'


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64

    def __init__(self, address: Tuple[str, int], password: str,
                 classroom: Optional[Classroom] = None) -> None:
        self.classroom = classroom or Classroom()
        self.password = password.encode()
        self.sessions: Dict[str, float] = {}
        self.files = static_files()
        self._slots = threading.BoundedSemaphore(MAX_CONNECTIONS)
        super().__init__(address, Handler)
        threading.Thread(target=self._purge_loop, daemon=True).start()

    def _purge_loop(self) -> None:
        while True:
            time.sleep(60)
            self.classroom.purge()
            now = time.time()
            for key, expires in list(self.sessions.items()):
                if expires < now:
                    self.sessions.pop(key, None)

    # One thread per connection, up to a limit. A silent connection only holds
    # its own thread, and only until the idle timeout.
    def process_request(self, request, client_address) -> None:
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._slots.release()
            raise

    def process_request_thread(self, request, client_address) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()

    def handle_error(self, request, client_address) -> None:
        import sys
        if not isinstance(sys.exc_info()[1], (ConnectionError, socket.timeout)):
            super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    server: Server
    protocol_version = 'HTTP/1.1'
    server_version, sys_version = 'classroom', ''
    timeout = IDLE_TIMEOUT_S

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path in self.server.files:
            self._send_file(self.server.files[path])
        else:
            self._api('GET', path)

    do_HEAD = do_GET

    def do_POST(self) -> None:
        self._api('POST', urlsplit(self.path).path)

    def do_DELETE(self) -> None:
        self._api('DELETE', urlsplit(self.path).path)

    # ── API ──────────────────────────────────────────────────────────────────

    def _api(self, method: str, path: str) -> None:
        try:
            body = self._read_body() if method != 'GET' else {}
            status, answer, headers = self._route(method, path, body)
        except ClassroomError as error:
            status, answer, headers = error.status, {'error': error.key}, {}
        self._send_json(status, answer, headers)

    def _route(self, method: str, path: str, body: dict) -> Tuple[int, object, dict]:
        room = self.server.classroom
        call = (method, path)
        if call == ('GET', '/healthz'):
            return 200, {'ok': True}, {}

        # Students
        if call == ('POST', '/api/join'):
            return 200, room.join(body.get('code'), body.get('name'), body.get('consent')), {}
        if call == ('POST', '/api/state'):
            return 200, room.report(self._bearer(), body.get('state')), {}
        if call == ('POST', '/api/leave'):
            room.leave(self._bearer())
            return 200, {'ok': True}, {}

        # Teacher
        if call == ('POST', '/api/login'):
            return self._login(body)
        if not path.startswith('/api/'):
            raise ClassroomError(404, 'not_found')
        session = self._session()
        if session is None:
            raise ClassroomError(401, 'login_required')
        if call == ('POST', '/api/logout'):
            self.server.sessions.pop(session, None)
            return 200, {'ok': True}, {'Set-Cookie': self._cookie('', 0)}
        if call == ('GET', '/api/classes'):
            return 200, room.list(), {}
        if call == ('POST', '/api/classes'):
            return 201, room.create(body.get('title')), {}

        match = re.fullmatch(r'/api/classes/([A-Z0-9]+)(?:/(end)|/students/([0-9a-f]+))?', path)
        if match:
            code, end, student = match.groups()
            if method == 'POST' and end:
                return 200, room.end(code), {}
            if method == 'DELETE' and student:
                room.remove_student(code, student)
                return 200, {'ok': True}, {}
            if method == 'GET' and not end and not student:
                return 200, room.view(code), {}
            if method == 'DELETE' and not end:
                room.delete(code)
                return 200, {'ok': True}, {}
        raise ClassroomError(404, 'not_found')

    # ── Sign-in ──────────────────────────────────────────────────────────────

    def _login(self, body: dict) -> Tuple[int, object, dict]:
        if not hmac.compare_digest(str(body.get('password', '')).encode(errors='replace'), self.server.password):
            time.sleep(1)   # slows guessing down
            raise ClassroomError(403, 'wrong_password')
        session = secrets.token_urlsafe(32)
        self.server.sessions[session] = time.time() + SESSION_S
        return 200, {'ok': True}, {'Set-Cookie': self._cookie(session, SESSION_S)}

    def _cookie(self, value: str, max_age: int) -> str:
        secure = '; Secure' if self.headers.get('X-Forwarded-Proto') == 'https' else ''
        return f'{COOKIE}={value}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Strict{secure}'

    def _session(self) -> Optional[str]:
        try:
            morsel = SimpleCookie(self.headers.get('Cookie', '')).get(COOKIE)
        except CookieError:
            return None
        if morsel is None or self.server.sessions.get(morsel.value, 0) < time.time():
            return None
        return morsel.value

    def _bearer(self) -> str:
        return self.headers.get('Authorization', '').removeprefix('Bearer ')

    # ── Reading and writing ──────────────────────────────────────────────────

    def _read_body(self) -> dict:
        """Only JSON is accepted, which also keeps plain cross-site forms out."""
        try:
            length = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY or self.headers.get('Transfer-Encoding'):
            self.close_connection = True   # the unread body would confuse the next request
            raise ClassroomError(413, 'bad_request')
        raw = self.rfile.read(length)
        if self.headers.get_content_type() != 'application/json':
            raise ClassroomError(415, 'bad_request')
        try:
            body = json.loads(raw or b'{}')
        except (ValueError, RecursionError):
            raise ClassroomError(400, 'bad_request') from None
        if not isinstance(body, dict):
            raise ClassroomError(400, 'bad_request')
        return body

    def _send_json(self, status: int, answer: object, headers: dict) -> None:
        self._send(status, json.dumps(answer).encode(),
                   {'Content-Type': 'application/json', 'Cache-Control': 'no-store', **headers})

    def _send_file(self, path: Path) -> None:
        raw, packed, etag = load(path, path.stat().st_mtime)
        headers = {'Content-Type': TYPES[path.suffix], 'Cache-Control': 'no-cache',
                   'ETag': etag, 'Vary': 'Accept-Encoding'}
        if etag in self.headers.get('If-None-Match', ''):
            self._send(304, b'', headers)
        elif packed is not raw and 'gzip' in self.headers.get('Accept-Encoding', ''):
            self._send(200, packed, {**headers, 'Content-Encoding': 'gzip'})
        else:
            self._send(200, raw, headers)

    def _send(self, status: int, data: bytes, headers: dict) -> None:
        self.send_response(status)
        for name, value in {**SECURITY_HEADERS, **headers}.items():
            self.send_header(name, value)
        if status != 304:
            self.send_header('Content-Length', str(len(data)))
        if self.close_connection:
            self.send_header('Connection', 'close')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def log_message(self, *_) -> None:
        pass   # request lines can hold class codes
