// Turns face measurements into 'looking', 'away' or 'absent'. No DOM, no camera.

export const LIMITS = { yaw: 28, up: 24, down: 22, eyesClosed: 0.6 };
export const HOLD_S = { looking: 0.6, away: 2, absent: 3 };
export const EYE_DEG = { yaw: 30, pitch: 25 };
const CALIBRATION = { samples: 8, maxYaw: 40, maxPitch: 40 };

const degrees = (radians) => (radians * 180) / Math.PI;

/**
 * One MediaPipe result as gaze angles in degrees, or null without a face.
 * Yaw grows towards the person's left, pitch grows upwards.
 */
export function toSample(result) {
  const matrix = result.facialTransformationMatrixes?.[0]?.data;
  const shapes = result.faceBlendshapes?.[0]?.categories;
  if (!matrix || !shapes) return null;

  // The third column of the column-major matrix is where the face points.
  const [x, y, z] = [matrix[8], matrix[9], matrix[10]];
  const length = Math.hypot(x, y, z) || 1;
  const s = Object.fromEntries(shapes.map((c) => [c.categoryName, c.score]));
  const eyeYaw = (s.eyeLookOutLeft + s.eyeLookInRight - s.eyeLookInLeft - s.eyeLookOutRight) / 2;
  const eyePitch = (s.eyeLookUpLeft + s.eyeLookUpRight - s.eyeLookDownLeft - s.eyeLookDownRight) / 2;
  return {
    yaw: degrees(Math.atan2(x, z)) + eyeYaw * EYE_DEG.yaw,
    pitch: degrees(Math.asin(y / length)) + eyePitch * EYE_DEG.pitch,
    closed: (s.eyeBlinkLeft + s.eyeBlinkRight) / 2,
  };
}

const median = (values) => {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.floor(sorted.length / 2)];
};

/** The pose while looking at the screen, or null when the samples are unusable. */
export function calibrate(samples) {
  const faces = samples.filter((s) => s && s.closed < LIMITS.eyesClosed);
  if (faces.length < CALIBRATION.samples) return null;
  const base = { yaw: median(faces.map((s) => s.yaw)), pitch: median(faces.map((s) => s.pitch)) };
  const usable = Math.abs(base.yaw) < CALIBRATION.maxYaw && Math.abs(base.pitch) < CALIBRATION.maxPitch;
  return usable ? base : null;
}

/** Blinks, glances and short dropouts do not change the state. */
export class AttentionTracker {
  constructor(base = { yaw: 0, pitch: 0 }) {
    this.base = base;
    this.reset();
  }

  /** Forget timing, for example after a pause. */
  reset() {
    this.state = null;
    this.lookingSince = this.notLookingSince = this.noFaceSince = null;
  }

  isLooking(sample) {
    if (!sample || sample.closed > LIMITS.eyesClosed) return false;
    const pitch = sample.pitch - this.base.pitch;
    return Math.abs(sample.yaw - this.base.yaw) <= LIMITS.yaw
      && pitch <= LIMITS.up && pitch >= -LIMITS.down;
  }

  /** Feed one frame at time t (seconds). Returns the state, null until it is known. */
  add(t, sample) {
    const looking = this.isLooking(sample);
    this.lookingSince = looking ? this.lookingSince ?? t : null;
    this.notLookingSince = looking ? null : this.notLookingSince ?? t;
    this.noFaceSince = sample ? null : this.noFaceSince ?? t;

    const held = (since, name) => since !== null && t - since >= HOLD_S[name];
    if (held(this.lookingSince, 'looking')) this.state = 'looking';
    else if (held(this.noFaceSince, 'absent')) this.state = 'absent';
    else if (sample && held(this.notLookingSince, 'away')) this.state = 'away';
    return this.state;
  }
}
