"""Start the classroom demo: python -m classroom"""

import argparse
import os
import sys
import webbrowser

from classroom.core import random_code
from classroom.server import Server

MIN_PASSWORD = 10


def main() -> None:
    parser = argparse.ArgumentParser(prog='python -m classroom', description=__doc__)
    parser.add_argument('--host', default='127.0.0.1',
                        help='use 0.0.0.0 on a hosting service (default: this computer only)')
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT', 8765)))
    parser.add_argument('--no-browser', action='store_true', help='do not open the teacher page')
    args = parser.parse_args()

    password = os.environ.get('CLASSROOM_PASSWORD', '')
    if password and len(password) < MIN_PASSWORD:
        sys.exit(f'CLASSROOM_PASSWORD needs at least {MIN_PASSWORD} characters.')
    generated = not password
    password = password or random_code(12)

    try:
        server = Server((args.host, args.port), password)
    except OSError as error:
        sys.exit(f'Cannot use port {args.port}: {error.strerror}. Try --port 8766.')

    url = f'http://localhost:{args.port}'
    print(f'Öğretmen / Teacher:  {url}/teacher')
    print(f'Öğrenci / Student:   {url}/')
    if generated:
        print(f'Parola / Password:   {password}   (CLASSROOM_PASSWORD ile sabitlenir)')
    print('Durdurmak için Ctrl+C / Press Ctrl+C to stop.', flush=True)
    if not args.no_browser and args.host == '127.0.0.1':
        webbrowser.open(f'{url}/teacher')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == '__main__':
    main()
