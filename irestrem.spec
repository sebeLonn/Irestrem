# Builds a self-contained Irestrem.app:
#     pyinstaller irestrem.spec --noconfirm --distpath dist/v2
from PyInstaller.utils.hooks import collect_dynamic_libs

VERSION = '2.0.1'

a = Analysis(
    ['main.py'],
    datas=[('irestrem/assets/face_landmarker.task', 'irestrem/assets')],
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
        'NSHighResolutionCapable': True,
        'NSCameraUsageDescription':
            'Irestrem ekrana uzaklığını, göz kırpmanı ve duruşunu ölçmek için kamerayı '
            'kullanır. Görüntü bilgisayarından çıkmaz. / Irestrem measures your screen '
            'distance, blinking and posture. Video never leaves your computer.',
    },
)
