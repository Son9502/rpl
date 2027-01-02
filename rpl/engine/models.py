"""Events and the game catalog (skills, activities, quests, checkpoints).

Shape errors (a missing field, a naive datetime) raise immediately: they are bugs in
the caller. Semantic problems (an unknown quest, a repeat completion) are not errors
here; `compute_state` rejects those events and records why.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum


class EventKind(StrEnum):
    ACTIVITY = "activity"
    QUEST_COMPLETED = "quest_completed"
    CHECKPOINT_REACHED = "checkpoint_reached"
    FREEZE_USED = "freeze_used"
    REVERSAL = "reversal"


class Source(StrEnum):
    AGENT = "agent"
    USER = "user"
    WORKER = "worker"


_REQUIRED_FIELDS: dict[EventKind, tuple[str, ...]] = {
    EventKind.ACTIVITY: ("activity_id", "amount"),
    EventKind.QUEST_COMPLETED: ("quest_id",),
    EventKind.CHECKPOINT_REACHED: ("checkpoint_id",),
    EventKind.FREEZE_USED: ("frozen_day",),
    EventKind.REVERSAL: ("reverses",),
}


@dataclass(frozen=True, slots=True)
class Event:
    """One append-only entry in the activity log."""

    id: str
    kind: EventKind
    occurred_at: datetime
    idempotency_key: str
    source: Source = Source.AGENT
    activity_id: str | None = None
    amount: float | None = None
    quest_id: str | None = None
    checkpoint_id: str | None = None
    reverses: str | None = None
    frozen_day: date | None = None
    note: str = ""

    def __post_init__(self) -> None:
        # Accept plain strings from storage or tool input.
        object.__setattr__(self, "kind", EventKind(self.kind))
        object.__setattr__(self, "source", Source(self.source))
        if self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() is None:
            raise ValueError(f"event {self.id}: occurred_at must be timezone-aware")
        if not self.idempotency_key:
            raise ValueError(f"event {self.id}: idempotency_key is required")
        for name in _REQUIRED_FIELDS[self.kind]:
            if getattr(self, name) is None:
                raise ValueError(f"event {self.id}: {self.kind} events need {name}")
        if self.amount is not None and self.amount <= 0:
            raise ValueError(f"event {self.id}: amount must be positive")


class Unit(StrEnum):
    MINUTES = "minutes"
    COUNT = "count"


class QuestType(StrEnum):
    MAIN = "main"
    SIDE = "side"
    DAILY = "daily"


@dataclass(frozen=True)
class Skill:
    """A node on the star chart. `requires` maps prerequisite skill id to minimum level."""

    id: str
    name: str
    requires: Mapping[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class Activity:
    """A real-life activity (hobby) mapped to skills by weight.

    `xp_rate` is XP per 15 minutes for MINUTES activities and XP per item for COUNT ones.
    """

    id: str
    name: str
    unit: Unit
    xp_rate: float
    skills: Mapping[str, float]
    daily_xp_cap: int | None = None


@dataclass(frozen=True)
class Quest:
    id: str
    name: str
    type: QuestType
    reward: int
    skills: Mapping[str, float] = field(default_factory=dict)
    repeatable: bool = False
    deadline: date | None = None


@dataclass(frozen=True)
class Checkpoint:
    """An ordered milestone in a quest line (`quest_id`)."""

    id: str
    quest_id: str
    order: int
    reward: int


class CatalogError(ValueError):
    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__("invalid catalog:\n- " + "\n- ".join(problems))


@dataclass(frozen=True)
class Catalog:
    skills: Mapping[str, Skill]
    activities: Mapping[str, Activity]
    quests: Mapping[str, Quest]
    checkpoints: Mapping[str, Checkpoint]

    @classmethod
    def build(
        cls,
        skills: Iterable[Skill] = (),
        activities: Iterable[Activity] = (),
        quests: Iterable[Quest] = (),
        checkpoints: Iterable[Checkpoint] = (),
    ) -> Catalog:
        problems: list[str] = []

        def index(items: Iterable, label: str) -> dict:
            out: dict = {}
            for item in items:
                if item.id in out:
                    problems.append(f"duplicate {label} id {item.id!r}")
                out[item.id] = item
            return out

        catalog = cls(
            skills=index(skills, "skill"),
            activities=index(activities, "activity"),
            quests=index(quests, "quest"),
            checkpoints=index(checkpoints, "checkpoint"),
        )
        if problems:
            raise CatalogError(problems)
        return catalog

    def checkpoints_for(self, quest_id: str) -> list[Checkpoint]:
        return sorted(
            (c for c in self.checkpoints.values() if c.quest_id == quest_id),
            key=lambda c: c.order,
        )
