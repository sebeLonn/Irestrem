"""The camera permission answer arrives through a real Objective-C block.

Run in a child process, because a wrong return value aborts the interpreter.
"""

import subprocess
import sys

import pytest

SCRIPT = '''
import AVFoundation
from Foundation import NSBlockOperation, NSOperationQueue
from PySide6.QtCore import QCoreApplication, QObject, QTimer, Signal

queue = NSOperationQueue.alloc().init()

class Device:
    @staticmethod
    def authorizationStatusForMediaType_(media):
        return 0

    @staticmethod
    def requestAccessForMediaType_completionHandler_(media, handler):
        queue.addOperation_(NSBlockOperation.blockOperationWithBlock_(lambda: handler(GRANTED)))

AVFoundation.AVCaptureDevice = Device

class Receiver(QObject):
    answered = Signal(bool)

app = QCoreApplication([])
receiver = Receiver()
receiver.answered.connect(lambda granted: (print('answer', granted), app.quit()))
from irestrem.camera import camera_permission
print(camera_permission(receiver.answered.emit))
QTimer.singleShot(5000, app.quit)
app.exec()
'''


@pytest.mark.skipif(sys.platform != 'darwin', reason='macOS only')
@pytest.mark.parametrize('granted', [True, False])
def test_answer_reaches_the_app_without_crashing(granted):
    result = subprocess.run([sys.executable, '-c', SCRIPT.replace('GRANTED', str(granted))],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr[-500:]
    assert result.stdout.split('\n')[:2] == ['asking', f'answer {granted}']
