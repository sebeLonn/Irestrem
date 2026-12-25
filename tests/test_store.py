import datetime as dt
import json

from irestrem.metrics import Calibration
from irestrem.store import History, Settings


def test_settings_round_trip(tmp_path):
    path = tmp_path / 'folder' / 'settings.json'
    saved = Settings(language='tr', interval_min=30, sound=False,
                     calibration=Calibration(1.4, 0.45, 1.0))
    saved.save(path)
    assert Settings.load(path) == saved


def test_broken_settings_fall_back(tmp_path):
    path = tmp_path / 'settings.json'
    for text in ('', '{', '[]', '{"interval_min": "x", "calibration": {"scale": 1}}'):
        path.write_text(text)
        settings = Settings.load(path)
        assert settings.interval_min == 20 and settings.calibration is None


def test_out_of_range_settings_are_limited(tmp_path):
    path = tmp_path / 'settings.json'
    path.write_text(json.dumps({'interval_min': 0, 'break_s': 99999, 'language': 'xx'}))
    settings = Settings.load(path)
    assert (settings.interval_min, settings.break_s) == (5, 120)
    assert settings.language in ('tr', 'en')


def at(day, hour, minute=0):
    return dt.datetime.combine(day, dt.time(hour, minute)).timestamp()


def test_history_by_day(tmp_path):
    today = dt.date(2026, 12, 25)
    yesterday = today - dt.timedelta(days=1)
    history = History(tmp_path / 'h.sqlite3')
    for minute in range(3):
        history.add(at(today, 9, minute), screen_s=60, distance_sum=60 * 50, distance_s=60,
                    blinks=12, blink_s=60, close_s=30)
    history.add(at(yesterday, 23, 59), screen_s=20)
    history.add_break(at(today, 10), 'done', 20)
    history.add_break(at(today, 11), 'natural', 60)
    history.add_break(at(today, 12), 'skipped', 3)
    history.close()

    history = History(tmp_path / 'h.sqlite3')
    day = history.day(today)
    assert (day.screen_s, day.close_s, day.avg_distance, day.blink_rate) == (180, 90, 50, 12)
    assert (day.breaks, day.skipped) == (2, 1)
    week = history.last_days(7, today)
    assert [d.screen_s for d in week] == [0, 0, 0, 0, 0, 20, 180]
    assert week[0].avg_distance is None

    history.clear()
    assert history.day(today).screen_s == 0
    history.close()


def test_returning_to_a_minute_adds_up():
    history = History(':memory:')
    day = dt.date(2026, 1, 1)
    history.add(at(day, 9), screen_s=10)
    history.flush()
    history.add(at(day, 9), screen_s=5)
    assert history.day(day).screen_s == 15
