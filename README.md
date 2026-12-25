# Irestrem

**Version 2.0.2** &nbsp;|&nbsp; macOS (Apple Silicon) &nbsp;|&nbsp; MIT License

Two separate tools:

1. **Irestrem** (`irestrem/`): measures how you sit at the screen and gives your eyes a break in time
2. **Attention Monitor** (`student/`, `teacher/`): classroom attention tracking, still at version 1.2

---

## Part 1: Irestrem, eye health

Irestrem lives in the menu bar. It measures screen distance, blinking and posture with the Mac's camera and schedules 20-20-20 breaks: every 20 minutes, look 6 metres away for 20 seconds. The interface is in Turkish and English.

<img src="docs/screenshots/today.png" width="720" alt="Today: an iris that fills until the next break, with distance, blinking and posture beside it">

<p>
<img src="docs/screenshots/history.png" width="355" alt="History: seven days of screen time as bars and a table">
<img src="docs/screenshots/break.png" width="355" alt="Full-screen break with a 20 second countdown">
</p>

*Screenshots show sample data.*

- **Breaks follow eye load.** Every second at the screen adds load, and sitting closer adds it faster. Leaning in for a moment does not trigger a break. Leaving the desk stops the clock, and a minute away counts as a break.
- **Distance, blinking and posture** come from MediaPipe Face Landmarker, 16 times a second.
- **History** for each day and week: screen time, breaks, distance and blinking.
- **Gentle hints** when you sit too close, blink rarely or slouch for a while.
- **Works without a camera** as a plain break timer.

| Distance | Break after (20 min setting) |
|----------|------------------------------|
| Under 40 cm | 8 min |
| 40 to 55 cm | 12 min |
| 55 to 80 cm | 20 min |
| Over 80 cm | 25 min |

Distance is approximate until you calibrate at 60 cm. Posture tracking needs that calibration too. Irestrem is a habit helper, not a medical device.

### Install

**[Download Irestrem for Mac](https://github.com/sebeLonn/Irestrem/releases/latest)** (Apple Silicon, macOS 15 or later)

1. Open the downloaded `.dmg` file and drag Irestrem to Applications.
2. Open Irestrem. macOS blocks it the first time, because the app is not notarised through a paid Apple account. Close the message.
3. Go to **System Settings > Privacy & Security**, scroll down and click **Open Anyway**, then **Open**. You do this once per download.
4. Allow the camera and click **Calibrate**.

After an update, macOS may ask for the camera again.

### Kurulum (Türkçe)

**[Mac için Irestrem'i indir](https://github.com/sebeLonn/Irestrem/releases/latest)** (Apple Silicon, macOS 15 veya üstü)

1. İndirdiğin `.dmg` dosyasını aç ve Irestrem'i Applications (Uygulamalar) klasörüne sürükle.
2. Irestrem'i aç. Uygulama Apple'a ücretli kayıtla onaylatılmadığı için macOS ilk seferde engeller. Uyarıyı kapat.
3. **Sistem Ayarları > Gizlilik ve Güvenlik** bölümünde aşağı kaydır, **Yine de Aç** düğmesine, ardından **Aç** düğmesine bas. Bunu her indirmede bir kez yaparsın.
4. Kamera iznini ver ve **Kalibre et** düğmesine bas.

Güncellemeden sonra macOS kamera iznini yeniden sorabilir.

### Run from source

You need a Mac with Apple Silicon and Python 3. Version 2.0 was built and tested with Python 3.14.

```bash
git clone https://github.com/sebeLonn/Irestrem.git
cd Irestrem
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python main.py                 # run
.venv/bin/python -m pytest               # test
tools/build_release.sh                   # build dist/release/Irestrem-<version>.dmg
```

### Where data lives

`~/Library/Application Support/Irestrem/` holds `settings.json` and `history.sqlite3`. Only numbers are stored. Video is processed in memory and never saved or sent.

---

## Part 2: Attention Monitor

> **Prototype, not ready for real classes.** The server has no login: anyone who knows its address can read or clear the student list. Attention tracking in schools may also be restricted where you live, so check local rules first.

A lightweight classroom attention tracking system that works alongside any video conferencing app (Zoom, Google Meet, Microsoft Teams). Students run a small app that watches the webcam locally; the teacher sees a live dashboard showing each student's gaze status. No video is ever transmitted — only a tiny JSON status update every 2 seconds.

The system is split into two separate packages so students only receive what they need and never see the teacher's server or dashboard.

### How It Works

```
Student machine                       Cloud (Railway)           Teacher machine
───────────────                       ───────────────           ───────────────
Webcam → student_client.py            attention_server          teacher_app.py
  │  (OpenCV face + eye detection)    (HTTPS, always on)    ┌── Enter server URL
  │  gaze_status, attention_score           │  GET /students │   on launch
  └──── POST /update (JSON, HTTPS) ────────►│               ─┘
        (no video, ~200 bytes/req)           └──────────────►  teacher_dashboard
                                                               (Tkinter grid)
```

### Gaze States

| Status | Meaning | Card colour |
|--------|---------|-------------|
| `present` | Face visible, eyes detected, facing screen | Green |
| `looking_away` | Face visible but head turned | Orange |
| `absent` | No face detected | Red |

### For students

```bash
pip3 install -r student/requirements.txt
python3 student/student_client.py
```

Enter the server address your teacher shared, then your name. A small window stays open during class. Video is processed on your computer and is not sent anywhere.

**macOS:** The webcam can be shared, so the Attention Monitor and your meeting app (Zoom, Meet, Teams) can both use it simultaneously.  
**Windows:** Only one app can hold the camera at a time — use OBS Virtual Camera so your meeting app uses the virtual feed and Attention Monitor uses the real one.

### For teachers

```bash
python3 teacher/teacher_app.py
```

Enter your server address and click **Connect**. The dashboard uses only the Python standard library.

The dashboard shows a card per connected student, sorted by urgency (absent → not looking → present), and refreshes every 3 seconds. Use the **Clear All Students** button in the header to reset the list mid-session without restarting.

### Server API

`teacher/attention_server.py` is set up for Railway (`Procfile`, `nixpacks.toml`) and exposes a plain HTTP/JSON API:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/update` | POST | Register or update a student's status |
| `/students` | GET | Return all current student statuses |
| `/status` | GET | Server health check (student count + uptime) |
| `/clear` | GET | Remove all students from memory |

Because CORS headers are set on all responses, a browser-based dashboard or extension can call the API directly with no proxy needed.

---

## Project structure

```
irestrem/            Eye health app
  scheduler.py       Break timing (eye load)
  metrics.py         Distance, blink and posture logic
  vision.py          MediaPipe face measurement
  camera.py          Camera thread
  controller.py      Connects everything, no widgets
  store.py           Settings and history
  mac.py             Menu bar, sounds, full-screen level
  ui/                Theme, widgets, windows, break screen
student/, teacher/   Attention Monitor
tools/               Icon, release build and its checks
irestrem.spec        App build configuration
tests/               Tests for both tools
```

---

## Privacy

**Irestrem:** video is processed in memory on your computer. Only numeric measurements are saved, and nothing is transmitted.

**Attention Monitor:** no video is ever transmitted. Only a small JSON payload (`name`, `status`, `attention_score`, `away_duration_s`) is sent from each student to the server every 2 seconds. The server holds this data in memory only — nothing is written to disk. All data is lost when the server stops.

---

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for the full version history. Version 1.2 is available under the tag `eski-surum-v1.2`.

---

## License

MIT License, see [LICENSE](LICENSE). `irestrem/assets/face_landmarker.task` is the Face Landmarker model from [Google MediaPipe](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker). The app includes Qt for Python under the LGPL, see [licenses/Qt](licenses/Qt/README.txt). All license texts are inside the app under `Contents/Resources/licenses`.
