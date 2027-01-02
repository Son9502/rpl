"""XP math for activities and splitting XP across skills.

Activity XP is computed from the running daily total, so logging 60 minutes at once
or as four 15-minute events awards the same XP. Math uses Fractions to avoid float drift.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from fractions import Fraction

from rpl.engine.models import Activity, Unit
from rpl.engine.rules import Rules


def _q(x: float) -> Fraction:
    return Fraction(str(x))


def _cumulative_xp(activity: Activity, amount_today: Fraction, rules: Rules) -> Fraction:
    rate = _q(activity.xp_rate)
    if activity.unit is Unit.COUNT:
        return amount_today * rate
    full = min(amount_today, Fraction(rules.full_rate_minutes_per_day))
    extra = amount_today - full
    effective = full + extra * _q(rules.diminished_rate)
    return effective / 15 * rate


def activity_xp(
    activity: Activity,
    amount: float,
    *,
    amount_before: float,
    xp_before: int,
    rules: Rules,
) -> int:
    """XP for one activity event, given what was already logged for it that day."""
    before = _q(amount_before)
    after = before + _q(amount)
    xp = math.floor(_cumulative_xp(activity, after, rules)) - math.floor(
        _cumulative_xp(activity, before, rules)
    )
    if activity.daily_xp_cap is not None:
        xp = max(0, min(xp, activity.daily_xp_cap - xp_before))
    return xp


def split_xp(xp: int, weights: Mapping[str, float]) -> dict[str, int]:
    """Split an integer XP amount by weight (largest remainder; ties go by skill id)."""
    if not weights or xp == 0:
        return {}
    total = sum(_q(w) for w in weights.values())
    shares = {skill: _q(w) / total * xp for skill, w in weights.items()}
    out = {skill: math.floor(share) for skill, share in shares.items()}
    leftover = xp - sum(out.values())
    by_remainder = sorted(shares, key=lambda s: (-(shares[s] - out[s]), s))
    for skill in by_remainder[:leftover]:
        out[skill] += 1
    return out
