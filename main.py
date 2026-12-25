"""Starts Irestrem: python main.py

With --check it loads the camera and face modules, reports and exits. Use it to
verify a fresh build without opening the camera.
"""

import sys


def check() -> int:
    import numpy as np

    from irestrem.camera import CameraThread  # noqa: F401
    from irestrem.mac import AVAILABLE
    from irestrem.vision import FaceAnalyzer
    analyzer = FaceAnalyzer()
    analyzer.analyze(np.zeros((480, 640, 3), np.uint8), 1.0)
    analyzer.close()
    print(f'OK (macOS integration: {AVAILABLE})')
    return 0


if __name__ == '__main__':
    if '--check' in sys.argv:
        sys.exit(check())
    from irestrem.app import main
    sys.exit(main())
