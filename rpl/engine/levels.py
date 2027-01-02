"""Turn an XP total into a level on a curve."""

from __future__ import annotations

from dataclasses import dataclass

from rpl.engine.rules import LevelCurve


@dataclass(frozen=True, slots=True)
class LevelProgress:
    level: int
    xp_into_level: int
    xp_for_next: int
    total_xp: int

    @property
    def xp_to_go(self) -> int:
        return self.xp_for_next - self.xp_into_level


def progress(total_xp: int, curve: LevelCurve) -> LevelProgress:
    if total_xp < 0:
        raise ValueError("total_xp cannot be negative")
    level, remaining = 1, total_xp
    while remaining >= (need := curve.xp_to_next(level)):
        remaining -= need
        level += 1
    return LevelProgress(level, remaining, need, total_xp)


def total_xp_for_level(level: int, curve: LevelCurve) -> int:
    """XP needed to reach the start of `level` from zero."""
    if level < 1:
        raise ValueError("levels start at 1")
    return sum(curve.xp_to_next(n) for n in range(1, level))
