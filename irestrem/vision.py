"""Face measurement with MediaPipe. Frames stay in memory on this computer."""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

from irestrem.metrics import FaceSample

MODEL_PATH = Path(__file__).parent / 'assets' / 'face_landmarker.task'


class FaceAnalyzer:
    def __init__(self) -> None:
        self._landmarker = vision.FaceLandmarker.create_from_options(
            vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
                running_mode=vision.RunningMode.VIDEO,
                output_face_blendshapes=True,
                output_facial_transformation_matrixes=True,
            ))
        self._last_ms = 0

    def analyze(self, frame_bgr: np.ndarray, t: float) -> FaceSample:
        # MediaPipe requires strictly increasing timestamps.
        self._last_ms = max(self._last_ms + 1, int(t * 1000))
        image = mp.Image(image_format=mp.ImageFormat.SRGB,
                         data=cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))
        result = self._landmarker.detect_for_video(image, self._last_ms)
        if not result.face_landmarks or not result.facial_transformation_matrixes:
            return FaceSample(t)

        matrix = np.asarray(result.facial_transformation_matrixes[0])
        ys = [p.y for p in result.face_landmarks[0]]
        blink = {c.category_name: c.score for c in result.face_blendshapes[0]
                 if c.category_name in ('eyeBlinkLeft', 'eyeBlinkRight')}
        return FaceSample(
            t=t,
            raw_distance=float(np.linalg.norm(matrix[:3, 3])),
            roll=math.degrees(math.atan2(matrix[1, 0], matrix[0, 0])),
            face_y=(min(ys) + max(ys)) / 2,
            eye_closed=sum(blink.values()) / max(len(blink), 1),
        )

    def close(self) -> None:
        self._landmarker.close()
