from datetime import date, timedelta

from rpl.engine import compute_streak

TODAY = date(2027, 1, 10)


def days_ago(*ns: int) -> set[date]:
    return {TODAY - timedelta(days=n) for n in ns}


def test_no_activity():
    s = compute_streak(set(), set(), TODAY)
    assert (s.current, s.longest, s.active_today, s.at_risk) == (0, 0, False, False)


def test_active_today_counts():
    s = compute_streak(days_ago(0, 1, 2), set(), TODAY)
    assert (s.current, s.longest, s.active_today, s.at_risk) == (3, 3, True, False)


def test_inactive_today_is_at_risk_not_broken():
    s = compute_streak(days_ago(1, 2), set(), TODAY)
    assert (s.current, s.at_risk) == (2, True)


def test_missed_day_breaks_the_streak():
    s = compute_streak(days_ago(0, 2, 3, 4), set(), TODAY)
    assert (s.current, s.longest) == (1, 3)


def test_freeze_bridges_without_counting():
    s = compute_streak(days_ago(0, 2, 3), days_ago(1), TODAY)
    assert (s.current, s.longest) == (3, 3)


def test_freeze_today_is_not_at_risk():
    s = compute_streak(days_ago(1), days_ago(0), TODAY)
    assert (s.current, s.at_risk) == (1, False)


def test_future_days_are_ignored_for_longest():
    s = compute_streak(days_ago(0) | {TODAY + timedelta(days=1)}, set(), TODAY)
    assert s.longest == 1
