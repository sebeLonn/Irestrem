// Turns face measurements into 'looking', 'away' or 'absent'. No DOM, no camera.

/** Eyes closed more than this do not look anywhere. */
const EYES_CLOSED = 0.6;
/** Where the corners of a screen are, in degrees from its middle, and how far
 *  past them still counts as looking at it. */
const EDGE = { yaw: 17, pitch: 10 };
const LIMIT = { yaw: 23, pitch: 15 };
/** The camera sees eyes move less than they do. How much less differs between
 *  people and directions, so the adjustment measures it. */
const GAIN = { usual: 1.6, min: 1, max: 2.4 };
const MIN_EYE_MOVE = { yaw: 3, pitch: 1.5 };
const MIN_SAMPLES = 3;        // per point of the adjustment
const MAX_CENTRE = 40;
const SMOOTH_FRAMES = 3;

// Seconds a state has to be true, and the share of frames that must agree.
const LOOKING_S = 0.8;
const AWAY_S = 1.6;
const ABSENT_S = 3;
const AGREE = 0.7;

// Corners of each eye and its iris centre in MediaPipe's face mesh.
const EYES = [[33, 133, 468], [362, 263, 473]];
const EYE_WIDTH_PER_RADIUS = 2.5;   // an eye opening is about 30 mm, an eyeball 12 mm in radius
const SHAPE_DEG = 32;               // what a fully scored eyeLook shape is worth

const degrees = (radians) => (radians * 180) / Math.PI;
const median = (values) => {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.floor(sorted.length / 2)];
};

/** Eye angles from where the iris sits between the corners of the eye. */
function irisAngles(points, aspect) {
  let [yaw, pitch] = [0, 0];
  for (const [from, to, iris] of EYES) {
    const at = (i) => [points[i].x * aspect, points[i].y];
    const [a, b, c] = [at(from), at(to), at(iris)];
    const [ex, ey] = [b[0] - a[0], b[1] - a[1]];
    const [dx, dy] = [c[0] - (a[0] + b[0]) / 2, c[1] - (a[1] + b[1]) / 2];
    const square = ex * ex + ey * ey || 1;
    const angle = (share) => degrees(Math.asin(Math.max(-1, Math.min(1, share * EYE_WIDTH_PER_RADIUS))));
    yaw += angle((dx * ex + dy * ey) / square) / EYES.length;
    pitch += angle((dx * ey - dy * ex) / square) / EYES.length;
  }
  return { yaw, pitch };
}

/**
 * One MediaPipe result as head and eye angles in degrees, or null without a face.
 * Yaw grows towards the person's left, pitch grows upwards.
 */
export function toSample(result, aspect = 4 / 3) {
  const matrix = result.facialTransformationMatrixes?.[0]?.data;
  const shapes = result.faceBlendshapes?.[0]?.categories;
  const points = result.faceLandmarks?.[0];
  if (!matrix || !shapes || !points) return null;

  // The third column of the column-major matrix is where the face points.
  const [x, y, z] = [matrix[8], matrix[9], matrix[10]];
  const length = Math.hypot(x, y, z) || 1;
  const s = Object.fromEntries(shapes.map((c) => [c.categoryName, c.score]));
  const shapeYaw = (s.eyeLookOutLeft + s.eyeLookInRight - s.eyeLookInLeft - s.eyeLookOutRight) / 2;
  const shapePitch = (s.eyeLookUpLeft + s.eyeLookUpRight - s.eyeLookDownLeft - s.eyeLookDownRight) / 2;
  const iris = irisAngles(points, aspect);
  // Two independent readings of the eyes. Their mean is steadier than either.
  return {
    head: { yaw: degrees(Math.atan2(x, z)), pitch: degrees(Math.asin(y / length)) },
    eyes: { yaw: (iris.yaw + shapeYaw * SHAPE_DEG) / 2, pitch: (iris.pitch + shapePitch * SHAPE_DEG) / 2 },
    closed: (s.eyeBlinkLeft + s.eyeBlinkRight) / 2,
  };
}

const AXES = ['yaw', 'pitch'];
const USUAL = [GAIN.usual, GAIN.usual];
export const NO_CALIBRATION = {
  head: { yaw: 0, pitch: 0 }, eyes: { yaw: 0, pitch: 0 }, gain: { yaw: USUAL, pitch: USUAL },
};

/** The middle pose of some samples, or null when the face was not clear enough. */
function middle(samples) {
  const open = samples.filter((s) => s && s.closed < EYES_CLOSED);
  if (open.length < MIN_SAMPLES) return null;
  const pose = (part) => Object.fromEntries(AXES.map((axis) => [axis, median(open.map((s) => s[part][axis]))]));
  return { head: pose('head'), eyes: pose('eyes') };
}

/**
 * Learns how this person looks at their screen.
 * `centre` holds samples from the middle of the screen. `corners` is a list of
 * { yaw, pitch, samples } where yaw and pitch are 1 or -1: left and up are 1.
 * Returns { base, followed }. base is null when no clear face was seen, and
 * followed tells whether the eyes went to the corners.
 */
export function calibrate(centre, corners = []) {
  const base = middle(centre);
  if (!base || AXES.some((axis) => Math.abs(base.head[axis]) > MAX_CENTRE)) return { base: null, followed: false };

  const seen = corners.map((c) => ({ ...c, pose: middle(c.samples) }));
  const gain = {};
  let followed = corners.length > 0;
  for (const axis of AXES) {
    // One gain for the negative side and one for the positive side.
    gain[axis] = [-1, 1].map((side) => {
      const poses = seen.filter((c) => c[axis] === side && c.pose).map((c) => c.pose);
      if (!poses.length) { followed = false; return GAIN.usual; }
      const moved = (part) => (side * poses.reduce((sum, p) => sum + p[part][axis] - base[part][axis], 0)) / poses.length;
      const [head, eyes] = [moved('head'), moved('eyes')];
      if (axis === 'yaw' && head + eyes < MIN_EYE_MOVE.yaw) followed = false;
      if (eyes < MIN_EYE_MOVE[axis]) return GAIN.usual;
      return Math.min(GAIN.max, Math.max(GAIN.min, (EDGE[axis] - head) / eyes));
    });
  }
  return { base: { ...base, gain: followed ? gain : NO_CALIBRATION.gain }, followed };
}

/** Degrees from the middle of the screen, head and eyes together. */
export function gaze(sample, base) {
  return Object.fromEntries(AXES.map((axis) => {
    const eyes = sample.eyes[axis] - base.eyes[axis];
    return [axis, sample.head[axis] - base.head[axis] + eyes * base.gain[axis][eyes < 0 ? 0 : 1]];
  }));
}

/** Blinks, quick glances and single wrong frames do not change the state. */
export class AttentionTracker {
  constructor(base = NO_CALIBRATION) {
    this.base = base;
    this.reset();
  }

  /** Forget timing, for example after a pause. */
  reset() {
    this.state = null;
    this.angles = [];   // the newest gazes, to even out jitter
    this.recent = [];   // { t, seen }, seen: 'in' the screen, 'out' of it, or 'none'
  }

  see(sample) {
    if (!sample || sample.closed > EYES_CLOSED) {
      this.angles = [];
      return sample ? 'out' : 'none';
    }
    this.angles = [...this.angles, gaze(sample, this.base)].slice(-SMOOTH_FRAMES);
    const inside = AXES.every((axis) => Math.abs(median(this.angles.map((a) => a[axis]))) <= LIMIT[axis]);
    return inside ? 'in' : 'out';
  }

  /** Feed one frame at time t (seconds). Returns the state, null until it is known. */
  add(t, sample) {
    this.recent.push({ t, seen: this.see(sample) });
    while (this.recent[0].t < t - ABSENT_S - 0.5) this.recent.shift();

    // True when `test` held for most frames of the last `seconds`.
    const held = (seconds, share, test) => {
      if (t - this.recent[0].t < seconds * 0.9) return false;
      const frames = this.recent.filter((f) => f.t >= t - seconds);
      return frames.filter(test).length >= frames.length * share;
    };
    const turnedAway = this.state === 'away'
      || this.recent.some((f) => f.t >= t - AWAY_S && f.seen === 'out');

    if (held(ABSENT_S, 0.9, (f) => f.seen === 'none')) this.state = 'absent';
    else if (held(LOOKING_S, AGREE, (f) => f.seen === 'in')) this.state = 'looking';
    // A face that vanishes without turning first is not called away.
    else if (turnedAway && held(AWAY_S, AGREE, (f) => f.seen !== 'in')) this.state = 'away';
    return this.state;
  }
}
