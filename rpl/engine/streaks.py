"""Daily streaks with freezes.

A streak counts consecutive active days. A frozen day keeps a streak alive without
adding to it. Today only breaks the streak once it ends, so an inactive today is
"at risk", not broken.
"""

from __future__ import annotations

from collections.abc import Set
from dataclasses import dataclass
from datetime import date, timedelta

_DAY = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class StreakState:
    current: int
    longest: int
    active_today: bool
    at_risk: bool


def compute_streak(active: Set[date], frozen: Set[date], today: date) -> StreakState:
    active_today = today in active
    covered_today = active_today or today in frozen

    current = 0
    day = today if covered_today else today - _DAY
    while day in active or day in frozen:
        if day in active:
            current += 1
        day -= _DAY

    longest = run = 0
    past = [d for d in active | frozen if d <= today]
    if past:
        day = min(past)
        while day <= today:
            if day in active:
                run += 1
            elif day not in frozen:
                run = 0
            longest = max(longest, run)
            day += _DAY

    return StreakState(
        current=current,
        longest=longest,
        active_today=active_today,
        at_risk=current > 0 and not covered_today,
    )
