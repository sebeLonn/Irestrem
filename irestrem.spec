# Builds a self-contained Irestrem.app:
#     pyinstaller irestrem.spec --noconfirm --distpath dist/v2
# tools/build_release.sh uses it to make the downloadable version.
import os
import re
from importlib.metadata import distributions
from pathlib import Path

from PyInstaller.utils.hooks import collect_dynamic_libs

VERSION = re.search(r"'(.+)'", Path('irestrem/__init__.py').read_text().split('__version__')[1])[1]


def licenses():
    """License files of every installed package, to ship inside the app."""
    found = [('LICENSE', 'licenses/Irestrem'), ('licenses/Qt', 'licenses/Qt')]
    build_only = {'pip', 'pyinstaller', 'pyinstaller-hooks-contrib', 'altgraph', 'macholib'}
    for package in distributions():
        if package.name.lower() in build_only:
            continue
        for file in package.files or []:
            if (re.search(r'licen[cs]e|copying|notice', file.name, re.I)
                    and '.dist-info' in str(file) and file.suffix != '.py'):
                found.append((str(file.locate()), f'licenses/{package.name}'))
    return found

a = Analysis(
    ['main.py'],
    datas=[('irestrem/assets/face_landmarker.task', 'irestrem/assets'), *licenses()],
    binaries=collect_dynamic_libs('mediapipe'),
    hiddenimports=['mediapipe.tasks.c'],
    excludes=['tkinter', 'pytest', 'IPython'],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, exclude_binaries=True, name='Irestrem', console=False)
files = COLLECT(exe, a.binaries, a.datas, name='Irestrem')
app = BUNDLE(
    files,
    name='Irestrem.app',
    icon='AppIcon.icns',
    bundle_identifier='com.irestrem.app',
    version=VERSION,
    info_plist={
        'CFBundleDisplayName': 'Irestrem',
        'LSMinimumSystemVersion': os.environ.get('MIN_MACOS', '15.0'),
        'NSHighResolutionCapable': True,
        'NSCameraUsageDescription':
            'Irestrem ekrana uzaklığını, göz kırpmanı ve duruşunu ölçmek için kamerayı '
            'kullanır. Görüntü bilgisayarından çıkmaz. / Irestrem measures your screen '
            'distance, blinking and posture. Video never leaves your computer.',
    },
)
