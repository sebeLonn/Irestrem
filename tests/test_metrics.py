import pytest

from irestrem.metrics import (DEFAULT_SCALE, Analyzer, BlinkCounter, Calibration,
                              FaceSample, distance_status)

FPS = 16


def blink_run(counter, seconds, every, open_level=0.1, start=0.0, length=3):
    for i in range(int(seconds * FPS)):
        closed = i % int(every * FPS) in range(5, 5 + length)
        counter.add(start + i / FPS, 0.9 if closed else open_level)


@pytest.mark.parametrize('cm,expected', [
    (20, 'too_close'), (39.9, 'too_close'), (40, 'close'), (54.9, 'close'),
    (55, 'good'), (79.9, 'good'), (80, 'far'), (150, 'far')])
def test_distance_bands(cm, expected):
    assert distance_status(cm) == expected


def test_distance_band_does_not_flicker_at_the_edge():
    assert distance_status(54.5, 'good') == 'good'
    assert distance_status(55.5, 'close') == 'close'
    assert distance_status(50, 'good') == 'close'


@pytest.mark.parametrize('open_level', [0.05, 0.35])
def test_blink_rate(open_level):
    counter = BlinkCounter()
    blink_run(counter, 90, every=4, open_level=open_level)
    assert counter.rate == pytest.approx(15, abs=1.1)


def test_blink_rate_needs_time():
    counter = BlinkCounter()
    blink_run(counter, 10, every=4)
    assert counter.rate is None


def test_long_closure_is_not_a_blink():
    counter = BlinkCounter()
    blink_run(counter, 60, every=6, length=20)
    assert counter.total == 0


def test_looking_down_does_not_stop_counting():
    counter = BlinkCounter()
    blink_run(counter, 20, every=4)
    before = counter.total
    for i in range(10 * FPS):
        counter.add(20 + i / FPS, 0.5)
    blink_run(counter, 40, every=4, start=30)
    assert counter.total >= before + 8


def test_time_without_a_face_does_not_lower_the_rate():
    counter = BlinkCounter()
    blink_run(counter, 60, every=4)
    for i in range(60 * FPS):
        counter.add(60 + i / FPS, None)
    assert counter.rate == pytest.approx(15, abs=1.1)


def feed(analyzer, start, seconds, raw=40.0, face_y=0.5, roll=0.0):
    for i in range(int(seconds * FPS)):
        reading = analyzer.add(FaceSample(start + i / FPS, raw, roll, face_y, 0.1))
    return reading


def test_calibration_fixes_the_distance():
    analyzer = Analyzer()
    assert feed(analyzer, 0, 3).distance_cm == pytest.approx(40 * DEFAULT_SCALE)
    assert analyzer.reading.posture is None
    analyzer.calibrate()
    assert feed(analyzer, 3, 3).distance_cm == pytest.approx(60)
    assert feed(analyzer, 6, 3, raw=20).distance_cm == pytest.approx(30)


def test_calibration_without_a_face_fails():
    analyzer = Analyzer()
    analyzer.add(FaceSample(0))
    assert analyzer.calibrate() is None


def test_posture():
    analyzer = Analyzer(Calibration(1.5, 0.5, 2.0))
    assert feed(analyzer, 0, 3).posture == 'good'
    assert feed(analyzer, 3, 3, face_y=0.7).posture == 'slouched'
    assert feed(analyzer, 6, 3, roll=25).posture == 'tilted'


def test_short_dropout_keeps_presence():
    analyzer = Analyzer()
    feed(analyzer, 0, 3)
    assert analyzer.add(FaceSample(5)).present
    assert not analyzer.add(FaceSample(7)).present
