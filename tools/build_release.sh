#!/bin/zsh
# Builds dist/release/Irestrem-<version>.dmg, ready to upload to GitHub.
# Needs an Apple Silicon Mac with Python 3.14:  tools/build_release.sh
set -euo pipefail
cd "${0:A:h}/.."

MIN_MACOS=15.0
VERSION=$(sed -n "s/^__version__ = '\(.*\)'/\1/p" irestrem/__init__.py)
OUT=dist/release
WORK=build/release
VENV=$WORK/venv
APP=$OUT/Irestrem.app
DMG=$OUT/Irestrem-$VERSION.dmg

mkdir -p $OUT $WORK/wheels
[[ -x $VENV/bin/python ]] || python3.14 -m venv $VENV
# Asking for older platforms avoids wheels that suit only this computer.
$VENV/bin/pip download -q --only-binary=:all: --platform macosx_13_0_arm64 \
    --platform macosx_13_0_universal2 --platform macosx_11_0_arm64 \
    --platform macosx_10_15_universal2 --platform macosx_10_13_universal2 \
    -d $WORK/wheels -r requirements-release.txt
$VENV/bin/pip install -q --no-index --find-links $WORK/wheels -r requirements-release.txt

QT_QPA_PLATFORM=offscreen $VENV/bin/python tools/make_icon.py
MIN_MACOS=$MIN_MACOS $VENV/bin/pyinstaller irestrem.spec --noconfirm --log-level WARN \
    --distpath $OUT --workpath $WORK/pyinstaller

$VENV/bin/python tools/check_bundle.py $APP $MIN_MACOS
codesign --verify --deep --strict $APP
$APP/Contents/MacOS/Irestrem --check 2>/dev/null

STAGE=$(mktemp -d)
trap 'rm -rf $STAGE' EXIT
ditto $APP $STAGE/Irestrem.app
ln -s /Applications $STAGE/Applications
cp tools/first_launch.txt "$STAGE/İlk açılış - First launch.txt"
hdiutil create -quiet -ov -volname "Irestrem $VERSION" -srcfolder $STAGE -format ULMO $DMG
hdiutil verify -quiet $DMG
(cd $OUT && shasum -a 256 ${DMG:t})
