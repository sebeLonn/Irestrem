import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';

// The web pages load these as modules without a package.json, so import by data URL.
const source = readFileSync(new URL('../classroom/web/attention.js', import.meta.url), 'utf8');
const { AttentionTracker, calibrate, gaze, toSample } = await import(`data:text/javascript,${encodeURIComponent(source)}`);

const pose = (head = [0, 0], eyes = [0, 0], closed = 0.1) => ({
  head: { yaw: head[0], pitch: head[1] }, eyes: { yaw: eyes[0], pitch: eyes[1] }, closed,
});
const SCREEN = pose();
const feed = (tracker, from, to, sample) => {
  let state;
  for (let t = from; t < to; t += 0.2) state = tracker.add(t, sample);
  return state;
};

/** A MediaPipe-style result: head turned in degrees, irises moved by a share of the eye width. */
const result = (yaw, pitch, iris = [0, 0], shapes = {}) => {
  const [a, b] = [(yaw * Math.PI) / 180, (pitch * Math.PI) / 180];
  const data = new Array(16).fill(0);
  data[8] = Math.sin(a) * Math.cos(b);
  data[9] = Math.sin(b);
  data[10] = Math.cos(a) * Math.cos(b);
  const points = [];
  for (const [from, to, centre, x] of [[33, 133, 468, 0.4], [362, 263, 473, 0.5]]) {
    points[from] = { x, y: 0.5 };
    points[to] = { x: x + 0.06, y: 0.5 };
    points[centre] = { x: x + 0.03 + iris[0] * 0.06, y: 0.5 - iris[1] * 0.06 * (4 / 3) };
  }
  const names = ['eyeBlinkLeft', 'eyeBlinkRight', ...['Up', 'Down', 'In', 'Out'].flatMap((d) => [`eyeLook${d}Left`, `eyeLook${d}Right`])];
  return {
    facialTransformationMatrixes: [{ data }],
    faceLandmarks: [points],
    faceBlendshapes: [{ categories: names.map((n) => ({ categoryName: n, score: shapes[n] ?? 0 })) }],
  };
};
const near = (a, b, by = 0.5) => assert.ok(Math.abs(a - b) < by, `${a} is not near ${b}`);

test('reads head and eyes separately, with the same signs', () => {
  const head = toSample(result(20, -10));
  near(head.head.yaw, 20);
  near(head.head.pitch, -10);
  near(head.eyes.yaw, 0);
  const left = toSample(result(0, 0, [0.2, 0.1], { eyeLookOutLeft: 1, eyeLookInRight: 1, eyeLookUpLeft: 1, eyeLookUpRight: 1 }));
  assert.ok(left.eyes.yaw > 25 && left.eyes.pitch > 15);
  assert.equal(toSample({ facialTransformationMatrixes: [], faceBlendshapes: [], faceLandmarks: [] }), null);
});

test('eyes alone are enough to look away', () => {
  // About what the camera reports for a 30 degree glance with a still head.
  for (const eyes of [[18, 0], [-18, 0], [0, -12], [0, 12]]) {
    const tracker = new AttentionTracker();
    assert.equal(feed(tracker, 0, 2, SCREEN), 'looking');
    assert.equal(feed(tracker, 2, 4.4, pose([0, 0], eyes)), 'away');
    assert.equal(feed(tracker, 4.4, 6, SCREEN), 'looking');
  }
});

test('a turned head with the eyes still on the screen is looking', () => {
  assert.equal(feed(new AttentionTracker(), 0, 4, pose([20, 0], [-12, 0])), 'looking');
});

test('a blink, a quick glance and single wrong frames keep the state', () => {
  const tracker = new AttentionTracker();
  feed(tracker, 0, 2, SCREEN);
  assert.equal(feed(tracker, 2, 2.4, pose([0, 0], [0, 0], 0.9)), 'looking');
  assert.equal(feed(tracker, 2.4, 3.2, pose([50, 0])), 'looking');
  assert.equal(feed(tracker, 3.2, 5, SCREEN), 'looking');
});

test('single wrong frames do not hide that someone looks away', () => {
  const tracker = new AttentionTracker();
  feed(tracker, 0, 2, SCREEN);
  let state;
  for (let i = 0; i < 14; i += 1) state = tracker.add(2 + i * 0.2, i % 5 === 4 ? SCREEN : pose([45, 0]));
  assert.equal(state, 'away');
});

test('long closed eyes count as away', () => {
  const tracker = new AttentionTracker();
  feed(tracker, 0, 2, SCREEN);
  assert.equal(feed(tracker, 2, 4.4, pose([0, 0], [0, 0], 0.9)), 'away');
});

test('no face becomes absent, a face lost while turning is away first', () => {
  const tracker = new AttentionTracker();
  feed(tracker, 0, 2, SCREEN);
  assert.equal(feed(tracker, 2, 4.4, null), 'looking');
  assert.equal(feed(tracker, 4.4, 6, null), 'absent');
  assert.equal(feed(tracker, 6, 7.4, SCREEN), 'looking');
  feed(tracker, 7.4, 8, pose([45, 0]));
  assert.equal(feed(tracker, 8, 9.6, null), 'away');
  assert.equal(feed(tracker, 9.6, 12, null), 'absent');
});

const corners = (left, right, up, down) => [[1, 1], [-1, 1], [-1, -1], [1, -1]].map(([yaw, pitch]) => ({
  yaw, pitch, samples: Array(5).fill(pose([25, -12], [yaw > 0 ? left : -right, pitch > 0 ? up : -down])),
}));

test('the adjustment learns the camera position and how far the eyes seem to move', () => {
  const centre = Array(5).fill(pose([25, -12]));
  const { base, followed } = calibrate(centre, corners(15, 8, 6, 5));
  assert.ok(followed);
  // Both edges of the screen end up equally far from its middle.
  near(gaze(pose([25, -12], [15, 0]), base).yaw, 17);
  near(gaze(pose([25, -12], [-8, 0]), base).yaw, -17);
  // Further than the edge is away, on the weak side too.
  assert.equal(feed(new AttentionTracker(base), 0, 3, pose([25, -12], [-8, 0])), 'looking');
  assert.equal(feed(new AttentionTracker(base), 0, 3, pose([25, -12], [-13, 0])), 'away');
});

test('the adjustment notices when the eyes did not follow', () => {
  const centre = Array(5).fill(pose([25, -12]));
  const { base, followed } = calibrate(centre, corners(0, 0, 0, 0));
  assert.equal(followed, false);
  assert.deepEqual(base.gain, calibrate(centre).base.gain);
});

test('the adjustment refuses too few faces and extreme poses', () => {
  assert.equal(calibrate([SCREEN, null, null, null]).base, null);
  assert.equal(calibrate(Array(5).fill(pose([60, 0]))).base, null);
});
