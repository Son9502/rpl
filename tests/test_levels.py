import pytest

from rpl.engine import LevelCurve, progress, total_xp_for_level

CURVE = LevelCurve(base=100, exponent=1.5)


def test_xp_to_next_follows_power_curve():
    assert CURVE.xp_to_next(1) == 100
    assert CURVE.xp_to_next(2) == 283  # 100 × 2^1.5 = 282.84
    assert CURVE.xp_to_next(4) == 800


def test_levels_start_at_one():
    with pytest.raises(ValueError):
        CURVE.xp_to_next(0)


@pytest.mark.parametrize(
    ("xp", "level", "into", "need"),
    [(0, 1, 0, 100), (99, 1, 99, 100), (100, 2, 0, 283), (382, 2, 282, 283), (383, 3, 0, 520)],
)
def test_progress(xp, level, into, need):
    p = progress(xp, CURVE)
    assert (p.level, p.xp_into_level, p.xp_for_next) == (level, into, need)
    assert p.xp_to_go == need - into


def test_total_xp_for_level_matches_progress():
    for level in range(1, 30):
        assert progress(total_xp_for_level(level, CURVE), CURVE).level == level


def test_negative_xp_is_an_error():
    with pytest.raises(ValueError):
        progress(-1, CURVE)
