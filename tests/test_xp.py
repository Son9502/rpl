from hypothesis import given
from hypothesis import strategies as st

from rpl.engine import Activity, Rules, Unit, activity_xp, split_xp

RULES = Rules()
GUITAR = Activity("guitar", "Guitar", Unit.MINUTES, 10, {"music": 0.8, "discipline": 0.2})
ISSUES = Activity("issues", "Issues", Unit.COUNT, 25, {"coding": 1}, daily_xp_cap=100)


def xp(activity, amount, before=0.0, xp_before=0):
    return activity_xp(activity, amount, amount_before=before, xp_before=xp_before, rules=RULES)


def test_ten_xp_per_fifteen_minutes():
    assert xp(GUITAR, 15) == 10
    assert xp(GUITAR, 45) == 30
    assert xp(GUITAR, 120) == 80


def test_half_rate_after_two_hours_in_a_day():
    assert xp(GUITAR, 150) == 90  # 80 + 30 min at half rate
    assert xp(GUITAR, 30, before=120) == 10


def test_partial_minutes_floor_per_running_total():
    assert xp(GUITAR, 7) == 4
    assert xp(GUITAR, 8, before=7) == 6  # 15 min total = 10 XP


def test_count_activity_with_daily_cap():
    assert xp(ISSUES, 2) == 50
    assert xp(ISSUES, 3, before=2, xp_before=50) == 50  # capped at 100 for the day
    assert xp(ISSUES, 1, before=5, xp_before=100) == 0


@given(st.lists(st.integers(min_value=1, max_value=90), min_size=1, max_size=12))
def test_splitting_a_session_never_changes_xp(chunks):
    total, before = 0, 0
    for minutes in chunks:
        total += xp(GUITAR, minutes, before=before)
        before += minutes
    assert total == xp(GUITAR, before)


def test_split_xp_by_weight():
    assert split_xp(10, {"music": 0.8, "discipline": 0.2}) == {"music": 8, "discipline": 2}
    assert split_xp(0, {"music": 1}) == {}
    assert split_xp(10, {}) == {}


def test_split_xp_ties_go_by_skill_id():
    assert split_xp(1, {"b": 0.5, "a": 0.5}) == {"a": 1, "b": 0}


@given(
    st.integers(min_value=0, max_value=10_000),
    st.dictionaries(st.sampled_from("abcdef"), st.floats(min_value=0.01, max_value=1), min_size=1),
)
def test_split_xp_always_sums_to_the_total(amount, weights):
    parts = split_xp(amount, weights)
    assert sum(parts.values()) == amount
    assert all(v >= 0 for v in parts.values())
