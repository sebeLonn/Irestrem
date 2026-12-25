import sys
import os
import time
import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'student'))
from attention_monitor import AttentionMonitor, AttentionResult


BLANK = np.zeros((480, 640, 3), dtype=np.uint8)


@pytest.fixture
def monitor():
    # Short away_threshold so tests don't have to wait 3 seconds
    return AttentionMonitor(history_window=10.0, away_threshold=0.1, fps_hint=30.0)


# ── process_frame on a blank (no-face) frame ────────────────────────────────

def test_blank_frame_status_is_absent(monitor):
    result = monitor.process_frame(BLANK)
    assert result.gaze_status == 'absent'


def test_blank_frame_is_attending_initially(monitor):
    # First frame — away_duration_s < away_threshold, so still attending
    result = monitor.process_frame(BLANK)
    assert result.is_attending is True


def test_blank_frame_attends_false_after_threshold(monitor):
    # Feed absent frames until away_threshold (0.1 s) passes
    for _ in range(5):
        result = monitor.process_frame(BLANK)
        time.sleep(0.05)
    assert result.is_attending is False


def test_attention_score_drops_with_absent_frames(monitor):
    # Feed many absent frames; rolling score should drop below 0.5
    for _ in range(60):
        result = monitor.process_frame(BLANK)
    assert result.attention_score < 0.5


def test_away_duration_grows(monitor):
    r1 = monitor.process_frame(BLANK)
    time.sleep(0.05)
    r2 = monitor.process_frame(BLANK)
    assert r2.away_duration_s >= r1.away_duration_s


# ── AttentionResult fields ───────────────────────────────────────────────────

def test_result_has_all_fields(monitor):
    result = monitor.process_frame(BLANK)
    assert isinstance(result, AttentionResult)
    assert isinstance(result.is_attending, bool)
    assert result.gaze_status in ('present', 'looking_away', 'absent')
    assert 0.0 <= result.confidence <= 1.0
    assert 0.0 <= result.attention_score <= 1.0
    assert result.away_duration_s >= 0.0
    assert result.total_absent_s >= 0.0
    assert result.eyes_detected in (0, 1, 2)


# ── get_session_stats ────────────────────────────────────────────────────────

def test_session_stats_keys(monitor):
    monitor.process_frame(BLANK)
    stats = monitor.get_session_stats()
    for key in ('session_duration_s', 'rolling_attention_pct',
                'total_absent_s', 'overall_attention_pct'):
        assert key in stats


def test_session_stats_types(monitor):
    monitor.process_frame(BLANK)
    stats = monitor.get_session_stats()
    assert isinstance(stats['session_duration_s'], float)
    assert isinstance(stats['rolling_attention_pct'], float)
    assert 0.0 <= stats['rolling_attention_pct'] <= 100.0
    assert 0.0 <= stats['overall_attention_pct'] <= 100.0


def test_session_duration_grows(monitor):
    monitor.process_frame(BLANK)
    s1 = monitor.get_session_stats()['session_duration_s']
    time.sleep(0.05)
    s2 = monitor.get_session_stats()['session_duration_s']
    assert s2 > s1


# ── reset() ─────────────────────────────────────────────────────────────────

def test_reset_clears_history(monitor):
    for _ in range(20):
        monitor.process_frame(BLANK)
    monitor.reset()
    # After reset, history is empty → score defaults to 1.0
    result = monitor.process_frame(BLANK)
    # After one absent frame the score is still 0.0 (only frame is absent)
    assert result.attention_score == pytest.approx(0.0)


def test_reset_clears_away_since(monitor):
    monitor.process_frame(BLANK)
    time.sleep(0.15)
    monitor.process_frame(BLANK)
    monitor.reset()
    result = monitor.process_frame(BLANK)
    # away_duration_s should be near 0 right after reset + one frame
    assert result.away_duration_s < 0.5


def test_reset_clears_total_absent(monitor):
    for _ in range(10):
        monitor.process_frame(BLANK)
        time.sleep(0.02)
    monitor.reset()
    stats = monitor.get_session_stats()
    assert stats['total_absent_s'] < 0.2


# ── draw_overlay ─────────────────────────────────────────────────────────────

def test_draw_overlay_returns_copy(monitor):
    result = monitor.process_frame(BLANK)
    out = monitor.draw_overlay(BLANK, result)
    assert out is not BLANK
    assert out.shape == BLANK.shape
