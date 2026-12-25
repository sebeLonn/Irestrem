import pytest

from irestrem.scheduler import CLOSE, FAR, GOOD, TOO_CLOSE, BreakScheduler


def run(s, seconds, present=True, status=GOOD, dt=0.5):
    events = []
    for _ in range(int(seconds / dt)):
        event = s.tick(dt, present, status)
        if event:
            events.append(event)
    return events


@pytest.mark.parametrize('status,minutes', [(TOO_CLOSE, 8), (CLOSE, 12), (GOOD, 20), (FAR, 25)])
def test_break_is_due_after_the_interval_for_the_distance(status, minutes):
    s = BreakScheduler(20)
    run(s, minutes * 60 - 5, status=status)
    assert not s.due
    run(s, 10, status=status)
    assert s.due


def test_leaning_in_briefly_does_not_trigger_an_early_break():
    s = BreakScheduler(20)
    run(s, 10 * 60)
    run(s, 10, status=TOO_CLOSE)
    assert not s.due
    assert s.load < 0.55


def test_nobody_at_the_desk_never_triggers_a_break():
    s = BreakScheduler(20)
    run(s, 60 * 60, present=False)
    assert not s.due and s.load == 0


def test_short_absence_pauses_and_long_absence_rests():
    s = BreakScheduler(20)
    run(s, 10 * 60)
    load = s.load
    assert run(s, 30, present=False) == []
    assert s.load == load
    run(s, 1)
    events = run(s, 90, present=False)
    assert [e.kind for e in events] == ['natural']
    assert s.load == 0


def test_absence_soon_after_a_break_is_not_recorded():
    s = BreakScheduler(20)
    run(s, 60)
    assert run(s, 120, present=False) == []


def test_sleeping_computer_counts_as_rest():
    s = BreakScheduler(20)
    run(s, 19 * 60)
    assert s.tick(3600, True, GOOD).kind == 'natural'
    assert s.load == 0


def test_break_finishes_by_itself():
    s = BreakScheduler(20, 20)
    s.start_break()
    events = run(s, 25)
    assert [(e.kind, e.duration_s) for e in events] == [('done', 20)]
    assert not s.in_break


def test_skip_resets_and_snooze_returns():
    s = BreakScheduler(20)
    s.start_break()
    assert s.skip_break().kind == 'skipped'
    assert s.load == 0
    s.start_break()
    s.snooze(5)
    assert s.remaining_s == 300
    run(s, 290)
    assert not s.due
    run(s, 15)
    assert s.due


def test_paused_does_nothing():
    s = BreakScheduler(20)
    s.paused = True
    run(s, 3600)
    assert s.load == 0 and not s.due


def test_clock_going_backwards_is_ignored():
    s = BreakScheduler(20)
    assert s.tick(-100, True, GOOD) is None
    assert s.load == 0
