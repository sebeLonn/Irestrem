import assert from 'node:assert/strict';
import test from 'node:test';
import { readFileSync } from 'node:fs';

// The web pages load these as modules without a package.json, so import by data URL.
const source = readFileSync(new URL('../classroom/web/attention.js', import.meta.url), 'utf8');
const { AttentionTracker, calibrate, toSample } = await import(`data:text/javascript,${encodeURIComponent(source)}`);

const SCREEN = { yaw: 0, pitch: 0, closed: 0.1 };
const feed = (tracker, from, to, sample) => {
  let state;
  for (let t = from; t < to; t += 0.2) state = tracker.add(t, sample);
  return state;
};

/** A MediaPipe-style result for a head turned by yaw and pitch degrees. */
const result = (yaw, pitch, shapes = {}) => {
  const [a, b] = [(yaw * Math.PI) / 180, (pitch * Math.PI) / 180];
  const data = new Array(16).fill(0);
  data[8] = Math.sin(a) * Math.cos(b);
  data[9] = Math.sin(b);
  data[10] = Math.cos(a) * Math.cos(b);
  const names = ['eyeBlinkLeft', 'eyeBlinkRight', ...['Up', 'Down', 'In', 'Out'].flatMap((d) => [`eyeLook${d}Left`, `eyeLook${d}Right`])];
  return {
    facialTransformationMatrixes: [{ data }],
    faceBlendshapes: [{ categories: names.map((n) => ({ categoryName: n, score: shapes[n] ?? 0 })) }],
  };
};

test('reads head direction and adds the eyes', () => {
  const head = toSample(result(20, -10));
  assert.ok(Math.abs(head.yaw - 20) < 1e-6 && Math.abs(head.pitch + 10) < 1e-6);
  const eyes = toSample(result(0, 0, { eyeLookOutLeft: 1, eyeLookInRight: 1 }));
  assert.ok(eyes.yaw > 20);
  assert.equal(toSample({ facialTransformationMatrixes: [], faceBlendshapes: [] }), null);
});

test('a blink or a quick glance keeps the state', () => {
  const tracker = new AttentionTracker();
  assert.equal(feed(tracker, 0, 2, SCREEN), 'looking');
  assert.equal(feed(tracker, 2, 2.4, { ...SCREEN, closed: 0.9 }), 'looking');
  assert.equal(feed(tracker, 2.4, 4, { ...SCREEN, yaw: 50 }), 'looking');
});

test('turning away, looking down and long closed eyes all count as away', () => {
  for (const sample of [{ ...SCREEN, yaw: -45 }, { ...SCREEN, pitch: -35 }, { ...SCREEN, closed: 0.9 }]) {
    const tracker = new AttentionTracker();
    feed(tracker, 0, 2, SCREEN);
    assert.equal(feed(tracker, 2, 5, sample), 'away');
    assert.equal(feed(tracker, 5, 6.2, SCREEN), 'looking');
  }
});

test('no face becomes absent, and stays so until a face is back', () => {
  const tracker = new AttentionTracker();
  feed(tracker, 0, 2, SCREEN);
  assert.equal(feed(tracker, 2, 9, null), 'absent');
  assert.equal(feed(tracker, 9, 10.5, SCREEN), 'looking');
});

test('calibration moves the centre for a camera beside the screen', () => {
  const side = { yaw: 25, pitch: -12, closed: 0.1 };
  const base = calibrate(Array(12).fill(side));
  assert.deepEqual(base, { yaw: 25, pitch: -12 });
  assert.equal(feed(new AttentionTracker(base), 0, 2, { ...side, yaw: 45 }), 'looking');
  assert.equal(feed(new AttentionTracker(), 0, 4, { ...side, yaw: 45 }), 'away');
});

test('calibration refuses too few faces and extreme poses', () => {
  assert.equal(calibrate([SCREEN, SCREEN, null, null]), null);
  assert.equal(calibrate(Array(12).fill({ ...SCREEN, yaw: 60 })), null);
});
