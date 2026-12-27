# Irestrem

**Version 2.0.2** &nbsp;|&nbsp; macOS (Apple Silicon) &nbsp;|&nbsp; MIT License

Two separate tools:

1. **Irestrem** (`irestrem/`): measures how you sit at the screen and gives your eyes a break in time
2. **Class Monitor** (`classroom/`): a classroom attention demo that runs in the browser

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

## Part 2: Class Monitor, classroom attention demo

> **For demos with volunteers, not for real lessons.** Germany's Bundesnetzagentur lists "an AI system that monitors the attention of students and/or teachers" as an [example of a practice prohibited by the EU AI Act](https://bundesnetzagentur.de/EN/Areas/Digitalisation/AI/08_ProhibitedPractices/start.html). Each case is judged on its own, so get legal advice before any use in a school. The result is an estimate and must not be used for grading.

Students open a link, enter a class code and their name, and allow the camera. The teacher sees a live card for each of them. Nobody installs anything. The interface is in Turkish and English.

<img src="docs/screenshots/class-board.png" width="720" alt="Teacher page: how many students look at the screen, a chart over the lesson, and a card per student">

<img src="docs/screenshots/class-join.png" width="720" alt="Join page: the form on the left, and what is measured and shown to the teacher on the right">

*Screenshots show sample data.*

### Try it on one computer

You need Python 3 and nothing else.

```bash
python3 -m classroom
```

The teacher page opens in your browser and the password is printed in the terminal. Start a class, then open the student link in a second window.

To choose your own password, set `CLASSROOM_PASSWORD` (at least 10 characters) before starting.

### Let other computers join

Browsers open the camera only on `localhost` or over HTTPS, so other computers need an HTTPS address. For a test, a temporary [Cloudflare Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/) gives you one without an account:

```bash
brew install cloudflared
cloudflared tunnel --url http://localhost:8765
```

Open the printed address with `/teacher` at the end and copy the student link from there. Traffic passes through Cloudflare, including names and states. Class Monitor is also set up for Railway (`Procfile`, `nixpacks.toml`). Set `CLASSROOM_PASSWORD` there.

### What the teacher sees

| State | Meaning |
|-------|---------|
| Looking at screen | Head and eyes point at the screen |
| Looking elsewhere | Head or eyes point away from the screen, or eyes are closed, for about 2 seconds |
| No face visible | No face for 3 seconds |
| Measuring paused | The student paused, or is still setting up |
| Cannot measure | The camera delivers no pictures, for example because the computer sleeps |
| No connection | Nothing received for 10 seconds |

Paused and unmeasured time never counts against a student. Someone taking notes or using a second screen shows as looking elsewhere.

Measurement uses MediaPipe Face Landmarker, 5 times a second, in the student's browser, also while another tab is in front. Head and eye direction are added up. At the start each student follows a dot to the corners of the screen for 9 seconds, which adjusts the measurement to their eyes, screen and camera.

### How it is protected

- The teacher signs in with a password. Each class has its own random code, and each student gets a private key, so nobody can report for someone else.
- Two students with the same name stay separate: "Ali" and "Ali (2)".
- Students see what is measured before joining, must agree to it, and see their own card exactly as the teacher does. They can pause or leave at any time.
- A student's browser reports its own state, so a determined student can fake it.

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
classroom/           Class Monitor
  core.py            Classes, students and time keeping
  server.py          Web server and sign-in
  web/               Student and teacher pages, MediaPipe for the browser
tools/               Icon, release build and its checks
irestrem.spec        App build configuration
tests/               Tests for both tools
```

---

## Privacy

**Irestrem:** video is processed in memory on your computer. Only numeric measurements are saved, and nothing is transmitted.

**Class Monitor:** video is processed in the student's browser and never sent. The server receives the name and one of the states above, about every 3 seconds, and keeps them in memory only. Leaving a class deletes the student's record at once. A class is deleted at most an hour after it ends, and it ends by itself after 8 hours. MediaPipe's browser version tries to send usage metrics to Google. The pages block this, along with every other outside connection.

---

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for the full version history. Version 1.2 is available under the tag `eski-surum-v1.2`.

---

## License

MIT License, see [LICENSE](LICENSE). `irestrem/assets/face_landmarker.task` is the Face Landmarker model from [Google MediaPipe](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker). `classroom/web/vendor/mediapipe` is MediaPipe Tasks Vision 1.5.0 under the Apache License 2.0. The app includes Qt for Python under the LGPL, see [licenses/Qt](licenses/Qt/README.txt). All license texts are inside the app under `Contents/Resources/licenses`.
