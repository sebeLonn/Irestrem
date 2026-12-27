import { api } from './api.js';
import { AttentionTracker, calibrate, toSample } from './attention.js';
import { createCard, ICONS } from './card.js';
import { errorText, startI18n, t } from './i18n.js';

const REPORT_MS = 3000;
const CHANGE_MS = 1000;       // a new state is sent sooner, but not more often than this
const STALE_MS = 3000;        // no new camera frame for this long means "cannot measure"
// The dot of the adjustment: the middle first, then the corners. left and up are 1.
const POINTS = [[0, 0], [1, 1], [-1, 1], [-1, -1], [1, -1]];
const POINT_MS = 1700;
const SETTLE_MS = 600;        // the eyes need this long to arrive at a new point
const WORKER_QUIET_MS = 1000; // without pictures from the worker, read the <video>
const $ = (id) => document.getElementById(id);

const video = $('video');
const session = load();       // { token, base }, kept for a page reload in this tab
let phase = 'join';           // join, preparing, ready, calibrating, problem, live, paused, done
let problem = null;
let landmarker = null;
let stream = null;
let tracker = null;
let samples = [];             // one list for each point of the adjustment
let unfollowed = 0;
let phaseSince = 0;
let state = 'paused';
let answer = null;
let frame = { time: -1, at: 0 };
let frames = null;            // worker that reads the camera, see frames.js
let picture = null;           // its newest picture, not measured yet
let pictureAt = -Infinity;
let report = { at: 0, state: null, busy: false, failed: false };
let doneKeys = null;

function load() {
  try { return JSON.parse(sessionStorage.getItem('session')) ?? {}; } catch { return {}; }
}
function save() {
  try { sessionStorage.setItem('session', JSON.stringify(session)); } catch { /* reload will need a new join */ }
}

// ── Drawing ─────────────────────────────────────────────────────────────────

const mine = createCard();
$('mine').append(mine.root);
const example = createCard();
$('example').append(example.root);

function draw() {
  $('join').hidden = phase !== 'join';
  $('session').hidden = phase === 'join' || phase === 'done';
  $('done').hidden = phase !== 'done';

  example.update({
    name: t('example_name'), state: 'looking', since_s: 95, score: 90,
    minutes: Object.fromEntries([85, 90, 100, 70, 95, 100, 40, 20, 65, 100, 100, 90].map((v, i) => [i, v])),
  }, 11);

  const live = phase === 'live' || phase === 'paused';
  $('live').hidden = !live;
  $('setup').hidden = live;
  $('class-title').textContent = answer?.title ?? '';
  if (live && answer) mine.update(answer.you, Math.floor(answer.elapsed_s / 60));
  $('pause').textContent = t(phase === 'paused' ? 'resume' : 'pause');
  $('recalibrate').hidden = phase === 'paused';
  $('live-error').textContent = report.failed ? t('connection_lost') : '';

  $('dots').hidden = phase !== 'calibrating';
  $('setup-title').textContent = phase === 'problem' ? '' : t(phase === 'ready' ? 'ready' : 'preparing');
  $('setup-text').textContent = phase === 'problem' ? t(problem) : t(phase === 'ready' ? 'ready_hint' : 'preparing_hint');
  $('retry').hidden = phase !== 'problem';
  $('adjust').hidden = phase !== 'ready';
  const mark = stream ? null : phase === 'paused' ? 'paused' : 'unknown';
  $('mirror-mark').innerHTML = mark ? ICONS[mark] : '';
  if (doneKeys) {
    $('done-title').textContent = t(doneKeys[0]);
    $('done-text').textContent = t(doneKeys[1]);
  }
}

function go(next) {
  phase = next;
  phaseSince = performance.now();
  draw();
}

function fail(key) {
  problem = key;
  state = 'paused';
  stopCamera();
  go('problem');
}

function finish(name, text = `${name}_text`) {
  leaveFullscreen();
  stopCamera();
  delete session.token;
  delete session.base;
  save();
  doneKeys = [`${name}_title`, text];
  go('done');
}

// ── Camera and face detection ───────────────────────────────────────────────

async function loadLandmarker() {
  const base = '/static/vendor/mediapipe';
  const { FaceLandmarker, FilesetResolver } = await import(`${base}/vision_bundle.mjs`);
  return FaceLandmarker.createFromOptions(await FilesetResolver.forVisionTasks(base), {
    baseOptions: { modelAssetPath: '/static/face_landmarker.task', delegate: 'CPU' },
    runningMode: 'VIDEO',
    numFaces: 1,
    outputFaceBlendshapes: true,
    outputFacialTransformationMatrixes: true,
  });
}

function stopCamera() {
  for (const track of stream?.getTracks() ?? []) track.stop();
  stream = null;
  video.srcObject = null;
  frames?.postMessage('stop');
  frames = null;
  picture?.close();
  picture = null;
  pictureAt = -Infinity;
}

/** Starts the picture worker. Browsers without support keep using the <video>. */
function startFrames(track) {
  const worker = new Worker('/static/frames.js');
  worker.addEventListener('message', ({ data }) => {
    if (frames !== worker) return data.close();
    picture?.close();
    picture = data;
    pictureAt = performance.now();
    tick();
  });
  worker.addEventListener('error', (event) => event.preventDefault());
  let copy = null;
  try {
    if ('MediaStreamTrackProcessor' in window) {
      const { readable } = new MediaStreamTrackProcessor({ track });
      worker.postMessage({ readable }, [readable]);
    } else {
      copy = track.clone();
      worker.postMessage({ track: copy }, [copy]);
    }
    frames = worker;
  } catch {
    copy?.stop();
    worker.terminate();
  }
}

async function startCamera() {
  stopCamera();
  go('preparing');
  state = 'paused';
  const attempt = phaseSince;
  const cancelled = () => phase !== 'preparing' || phaseSince !== attempt;
  let opened;
  try {
    opened = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' }, audio: false,
    });
  } catch (error) {
    if (!cancelled()) {
      fail({ NotAllowedError: 'camera_denied', NotFoundError: 'camera_missing' }[error.name] ?? 'camera_busy');
    }
    return;
  }
  if (cancelled()) {   // the student left while the permission question was open
    for (const track of opened.getTracks()) track.stop();
    return;
  }
  stream = opened;
  stream.getVideoTracks()[0].addEventListener('ended', () => { if (stream === opened) fail('camera_busy'); });
  video.srcObject = stream;
  video.play().catch(() => {});
  startFrames(stream.getVideoTracks()[0]);
  try {
    landmarker ??= await loadLandmarker();
  } catch (error) {
    console.error(error);
    if (!cancelled()) fail('model_failed');
    return;
  }
  if (cancelled()) return;
  frame = { time: -1, at: performance.now() };
  if (session.base?.gain) startMeasuring();
  else go('ready');
}

/** Needs a click, browsers allow full screen only then. */
async function startCalibrating() {
  state = 'paused';
  try {
    await document.documentElement.requestFullscreen();
    await new Promise((resolve) => setTimeout(resolve, 500));   // the browser's own message and animation
  } catch { /* the middle alone still works, see finishCalibrating */ }
  if (!stream) return;
  samples = POINTS.map(() => []);
  moveDot(0);
  go('calibrating');
}

function moveDot(point) {
  const [left, up] = POINTS[point];
  $('dot').style.left = `${50 - 46 * left}%`;
  $('dot').style.top = `${50 - 45 * up}%`;
}

function calibrateStep(now, sample) {
  // Corners of a small window say nothing about the edges of the screen.
  const points = document.fullscreenElement ? POINTS.length : 1;
  const point = Math.floor((now - phaseSince) / POINT_MS);
  if (point >= points) return finishCalibrating(points);
  moveDot(point);
  if (sample && (now - phaseSince) % POINT_MS > SETTLE_MS) samples[point].push(sample);
}

function finishCalibrating(points) {
  const corners = POINTS.slice(1, points).map(([yaw, pitch], i) => ({ yaw, pitch, samples: samples[i + 1] }));
  const { base, followed } = calibrate(samples[0], corners);
  leaveFullscreen();
  if (!base) return fail('calibrate_failed');
  // After a second try the usual values have to do.
  if (corners.length && !followed && ++unfollowed < 2) return fail('calibrate_unfollowed');
  unfollowed = 0;
  session.base = base;
  save();
  startMeasuring();
}

function leaveFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
}

function startMeasuring() {
  tracker = new AttentionTracker(session.base);
  state = 'paused';
  go('live');
}

/** Reads the newest camera frame. Returns undefined when there is none. */
function readFrame(now) {
  let source = picture;
  picture = null;
  if (!source) {
    if (now - pictureAt < WORKER_QUIET_MS) return undefined;
    if (video.readyState < 2 || video.currentTime === frame.time) return undefined;
    source = video;
  }
  frame = { time: video.currentTime, at: now };
  try {
    const aspect = source === video ? video.videoWidth / video.videoHeight : source.width / source.height;
    return toSample(landmarker.detectForVideo(source, now), aspect);
  } catch (error) {
    console.error(error);
    return undefined;
  } finally {
    if (source !== video) source.close();
  }
}

function measure(now) {
  const quiet = now - frame.at > STALE_MS;
  const sample = readFrame(now);
  if (phase === 'calibrating') calibrateStep(now, sample);
  else if (quiet) {
    // Frames stopped: a hidden tab or a sleeping computer, not an absent student.
    tracker.reset();
    state = 'unknown';
  } else if (sample !== undefined) {
    state = tracker.add(now / 1000, sample) ?? state;
  }
}

// ── Reporting ───────────────────────────────────────────────────────────────

async function send(now) {
  const wait = state === report.state ? REPORT_MS : CHANGE_MS;
  if (report.busy || now - report.at < wait) return;
  report = { ...report, at: now, state, busy: true };
  const { token } = session;
  try {
    const received = await api('POST', '/api/state', { state }, token);
    if (session.token !== token) return;
    answer = received;
    report.failed = false;
  } catch (error) {
    if (session.token !== token) return;
    if (error.status === 410) return finish('ended');
    if (error.status === 401) return finish('removed');
    report.failed = true;
  } finally {
    report.busy = false;
  }
  draw();
}

function tick() {
  const now = performance.now();
  if (phase === 'calibrating' || phase === 'live') measure(now);
  if (session.token) send(now);
}
new Worker('/static/ticker.js').addEventListener('message', tick);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && stream) video.play().catch(() => {});   // Safari pauses the preview
});

// ── Buttons ─────────────────────────────────────────────────────────────────

$('join-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = event.submitter ?? $('join-form').querySelector('button');
  button.disabled = true;
  $('join-error').textContent = '';
  try {
    answer = await api('POST', '/api/join', {
      code: $('code').value, name: $('name').value, consent: $('consent').checked,
    });
    session.token = answer.token;
    delete session.base;
    save();
    startCamera();
  } catch (error) {
    $('join-error').textContent = errorText(error.key);
  } finally {
    button.disabled = false;
  }
});

$('retry').addEventListener('click', startCamera);
$('recalibrate').addEventListener('click', startCalibrating);
$('adjust').addEventListener('click', startCalibrating);
document.addEventListener('fullscreenchange', () => {
  // Escape during the adjustment
  if (!document.fullscreenElement && phase === 'calibrating') go(session.base?.gain ? 'live' : 'ready');
});
$('pause').addEventListener('click', () => {
  if (phase === 'paused') return startCamera();
  stopCamera();
  state = 'paused';
  go('paused');
});
$('leave').addEventListener('click', async () => {
  const { token } = session;
  stopCamera();
  $('leave').disabled = true;
  let deleted = true;
  try {
    await api('POST', '/api/leave', {}, token);
  } catch (error) {
    deleted = error.status === 401;   // already gone on the server
  }
  $('leave').disabled = false;
  if (session.token === token) finish('left', deleted ? 'left_text' : 'left_pending_text');
});
$('again').addEventListener('click', () => { doneKeys = null; answer = null; go('join'); });

// ── Start ───────────────────────────────────────────────────────────────────

const usable = window.isSecureContext && navigator.mediaDevices;
$('insecure').hidden = Boolean(usable);
$('join-form').querySelector('button').disabled = !usable;
$('code').value = new URLSearchParams(location.search).get('code') ?? '';
startI18n(draw);
if (session.token && usable) startCamera();
else $($('code').value ? 'name' : 'code').focus();
