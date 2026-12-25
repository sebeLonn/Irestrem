"""Fails when a bundled library needs a newer macOS than the app promises,
or refers to a library that exists only on the build computer.

    python tools/check_bundle.py Irestrem.app 15.0
"""

import re
import subprocess
import sys
from pathlib import Path

MAGIC = (b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe')


def version(text: str) -> tuple:
    return tuple(int(n) for n in text.split('.')[:2])


def main(app: str, limit: str) -> int:
    problems, checked = [], 0
    for path in Path(app).rglob('*'):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open('rb') as file:
            if file.read(4) not in MAGIC:
                continue
        checked += 1
        out = subprocess.run(['otool', '-arch', 'arm64', '-l', str(path)],
                             capture_output=True, text=True, check=True).stdout
        needs = (re.search(r'\bminos (\S+)', out)
                 or re.search(r'LC_VERSION_MIN_MACOSX\n.*\n\s+version (\S+)', out))
        if needs is None:
            problems.append(f'{path}: no arm64 macOS version found')
        elif version(needs[1]) > version(limit):
            problems.append(f'{path}: needs macOS {needs[1]}')
        for library in re.findall(r'cmd LC_LOAD_DYLIB\n.*\n\s+name (\S+)', out):
            if library.startswith('/') and not library.startswith(('/usr/lib/', '/System/')):
                problems.append(f'{path}: refers to {library}')
    print(*problems, sep='\n', end='\n' if problems else '')
    print(f'{checked} libraries checked, {len(problems)} problems')
    return 1 if problems or not checked else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
