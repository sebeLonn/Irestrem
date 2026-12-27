# Changelog

All notable changes to this project are documented here.

---

## Unreleased

### Class Monitor (classroom demo), rewritten
- Runs in the browser: students join with a link and a class code, and the teacher page needs no app.
- New turquoise and white interface in Turkish and English, with a chart over the lesson.
- Teacher sign-in, a random code per class, and a private key per student. Students with the same name no longer overwrite each other.
- MediaPipe replaces Haar cascades. Glances with a still head count too, after a 9 second adjustment to each student's eyes.
- Students see what is measured, must agree before joining, and can pause or leave. Leaving deletes their record.
- A silent connection no longer blocks the server.
- The old desktop apps in `student/` and `teacher/` are removed. They remain under the tag `eski-surum-v1.2`.

---

## [2.0.2] — 2026-12-25

- First ready-made download: a `.dmg` for Apple Silicon Macs with macOS 15 or later.
- The build uses library versions that run on macOS 15, and checks this automatically.
- License texts ship inside the app.

---

## [2.0.1] — 2026-12-25

- Fixed a crash on first launch, right after answering the camera permission question.
- Fixed the camera never starting after permission was granted.

---

## [2.0.0] — 2026-12-25

### Irestrem (eye health app), rewritten
- New burgundy and black interface built with Qt, in Turkish and English, with a menu bar countdown and full-screen breaks.
- Breaks follow accumulated eye load. A short lean forward no longer triggers one, and time away from the desk pauses the clock.
- MediaPipe Face Landmarker replaces Haar cascades. Blink rate and posture are new.
- Calibration, settings and daily and weekly history are saved.
- Self-contained `Irestrem.app` built with PyInstaller.

Version 1.2 is kept under the git tag `eski-surum-v1.2`. The Attention Monitor is unchanged.

---

## [1.2.0] — 2026-05-30

### Student client
- Camera capture moved from a background thread to the Tkinter main thread via `root.after(33, _camera_step)`, eliminating a macOS AVFoundation / NSRunLoop conflict that could cause intermittent crashes on Apple Silicon.
- HTTPS is now the default scheme when the student enters a bare `host:port` address (previously defaulted to HTTP).
- SSL certificate verification uses an unverified context for local-network servers, so self-signed setups work out of the box without manual cert installation.
- Removed the intermediate `queue.Queue` between the camera and sender threads — UI is updated directly in `_camera_step`, reducing latency.
- Camera is released cleanly on window close.
- `certifi` added to the py2app bundle and `student/requirements.txt`.

### Teacher dashboard & server
- Added **Clear All Students** button in the dashboard header.
- New server endpoint `DELETE /clear` (also accepts `GET /clear`) — removes all current student entries from memory so the teacher can reset the list mid-session without restarting.

### Build
- `strip: False` set in all three `setup.py` files to preserve debug symbols and avoid strip-related build failures on newer Xcode toolchains.
- All bundle versions bumped to `1.2.0`.

---

## [1.1.0] — 2026-05-01

### Added
- **Attention Monitor system** — real-time classroom attention tracking that works alongside any video conferencing app (Zoom, Google Meet, Microsoft Teams).
- Student package (`student/`) with `AttentionMonitor.app` — double-clickable macOS app bundle, no terminal needed.
- Teacher package (`teacher/`) with `TeacherDashboard.app` — starts the HTTP server automatically and shows a live grid of student attention states.
- `attention_monitor.py` — standalone gaze detection module (face + eye Haar cascades, majority-vote smoothing, rolling attention score).
- `teacher/attention_server.py` — minimal stdlib HTTP server (`POST /update`, `GET /students`, `GET /status`).
- `teacher/teacher_dashboard.py` — Tkinter dashboard with per-student cards sorted by urgency.
- `teacher/teacher_app.py` — combined launcher that starts the server thread, detects the local IP, and opens the dashboard.
- Project separated into two self-contained packages so students receive only the files they need.

---

## [1.0.0] — 2026-04-15

### Added
- **Eye Strain Prevention app** (`main.py`, `ui.py`, `detector.py`, `tracker.py`, `notifier.py`).
- Real-time face distance estimation using OpenCV Haar cascades and the pinhole camera model.
- Dynamic break scheduling: interval adapts to measured distance (8 / 12 / 20 / 25 minutes).
- Live camera preview with colour-coded bounding box.
- Full-screen 20-second eye-break pop-up with countdown.
- macOS menu bar status item (`👁 MM:SS`) via PyObjC.
- Native macOS system notifications (osascript) with Ping sound.
- Session statistics: duration, breaks taken, dominant posture.
- One-click calibration at a known 60 cm reference distance.
- `app_icon.py` — programmatic icon generator (PNG + ICNS, all macOS sizes).
- `setup.py` — py2app build configuration for `Irestrem.app`.
- MIT License.
