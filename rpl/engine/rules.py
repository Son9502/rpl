"""Tunable numbers. Defaults follow the README's starting numbers; tune after real use."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field

from rpl.engine.models import Catalog, CatalogError, QuestType

_WEIGHT_TOLERANCE = 1e-9


@dataclass(frozen=True)
class LevelCurve:
    """XP needed to go from `level` to `level + 1` is `base × level^exponent`, rounded."""

    base: float
    exponent: float

    def xp_to_next(self, level: int) -> int:
        if level < 1:
            raise ValueError("levels start at 1")
        return math.floor(self.base * level**self.exponent + 0.5)


def _default_reward_ranges() -> dict[QuestType, tuple[int, int]]:
    return {
        QuestType.DAILY: (10, 25),
        QuestType.SIDE: (25, 100),
        QuestType.MAIN: (200, 500),
    }


@dataclass(frozen=True)
class Rules:
    player_curve: LevelCurve = LevelCurve(base=100, exponent=1.5)
    # Slower than the player curve so the star chart fills in over months.
    skill_curve: LevelCurve = LevelCurve(base=150, exponent=1.6)
    # Minutes of one activity per day at full rate; past this, XP is multiplied by
    # `diminished_rate`.
    full_rate_minutes_per_day: int = 120
    diminished_rate: float = 0.5
    quest_reward_ranges: Mapping[QuestType, tuple[int, int]] = field(
        default_factory=_default_reward_ranges
    )
    checkpoint_multiplier: float = 1.5


def validate_catalog(catalog: Catalog, rules: Rules) -> None:
    """Raise CatalogError listing every problem, or return None if the catalog is valid."""
    problems: list[str] = []

    def check_weights(owner: str, weights: Mapping[str, float], allow_empty: bool) -> None:
        if not weights:
            if not allow_empty:
                problems.append(f"{owner} maps to no skills")
            return
        for skill_id, weight in weights.items():
            if skill_id not in catalog.skills:
                problems.append(f"{owner} maps to unknown skill {skill_id!r}")
            if weight <= 0:
                problems.append(f"{owner} has a non-positive weight for {skill_id!r}")
        if abs(sum(weights.values()) - 1) > _WEIGHT_TOLERANCE:
            problems.append(f"{owner} skill weights sum to {sum(weights.values())}, not 1")

    for skill in catalog.skills.values():
        for req, level in skill.requires.items():
            if req not in catalog.skills:
                problems.append(f"skill {skill.id!r} requires unknown skill {req!r}")
            if level < 1:
                problems.append(f"skill {skill.id!r} requires {req!r} at level {level} (< 1)")

    for activity in catalog.activities.values():
        if activity.xp_rate <= 0:
            problems.append(f"activity {activity.id!r} has a non-positive xp_rate")
        if activity.daily_xp_cap is not None and activity.daily_xp_cap < 0:
            problems.append(f"activity {activity.id!r} has a negative daily_xp_cap")
        check_weights(f"activity {activity.id!r}", activity.skills, allow_empty=False)

    for quest in catalog.quests.values():
        low, high = rules.quest_reward_ranges[quest.type]
        if not low <= quest.reward <= high:
            problems.append(
                f"quest {quest.id!r} reward {quest.reward} is outside the "
                f"{quest.type} range {low}–{high}"
            )
        check_weights(f"quest {quest.id!r}", quest.skills, allow_empty=True)

    seen_orders: set[tuple[str, int]] = set()
    for cp in catalog.checkpoints.values():
        if cp.quest_id not in catalog.quests:
            problems.append(f"checkpoint {cp.id!r} belongs to unknown quest {cp.quest_id!r}")
        if cp.reward < 0:
            problems.append(f"checkpoint {cp.id!r} has a negative reward")
        if (cp.quest_id, cp.order) in seen_orders:
            problems.append(f"quest {cp.quest_id!r} has two checkpoints with order {cp.order}")
        seen_orders.add((cp.quest_id, cp.order))

    if problems:
        raise CatalogError(problems)
