"""Shared sample data. Made-up catalog and events only; never real player data."""

from __future__ import annotations

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from rpl.engine import (
    Activity,
    Catalog,
    Checkpoint,
    Event,
    EventKind,
    Quest,
    QuestType,
    Skill,
    Unit,
)

TZ = ZoneInfo("America/Los_Angeles")


def local(day: str, hhmm: str = "12:00") -> datetime:
    return datetime.combine(date.fromisoformat(day), time.fromisoformat(hhmm), tzinfo=TZ)


def sample_catalog() -> Catalog:
    return Catalog.build(
        skills=[
            Skill("music", "Music"),
            Skill("discipline", "Discipline"),
            Skill("coding", "Coding"),
            Skill("fitness", "Fitness"),
            Skill("composing", "Composing", requires={"music": 2}),
        ],
        activities=[
            Activity("guitar", "Guitar", Unit.MINUTES, 10, {"music": 0.8, "discipline": 0.2}),
            Activity("run", "Running", Unit.MINUTES, 10, {"fitness": 1}),
            Activity("issues", "Closed issues", Unit.COUNT, 25, {"coding": 1}, daily_xp_cap=100),
        ],
        quests=[
            Quest("practice", "Daily practice", QuestType.DAILY, 15, {"music": 1}),
            Quest("portfolio", "Ship the portfolio", QuestType.MAIN, 300, {"coding": 1}),
            Quest("bike", "Fix the bike", QuestType.SIDE, 50),
            Quest("tidy", "Tidy the desk", QuestType.SIDE, 25, repeatable=True),
        ],
        checkpoints=[
            Checkpoint("cp1", "portfolio", 1, 100),
            Checkpoint("cp2", "portfolio", 2, 100),
        ],
    )


class Log:
    """Builds events with sequential ids; the idempotency key defaults to the id."""

    def __init__(self) -> None:
        self.events: list[Event] = []

    def add(self, kind: EventKind, when: datetime, key: str | None = None, **fields) -> Event:
        event_id = f"e{len(self.events) + 1:03d}"
        event = Event(
            id=event_id, kind=kind, occurred_at=when, idempotency_key=key or event_id, **fields
        )
        self.events.append(event)
        return event

    def activity(self, activity_id: str, amount: float, when: datetime, **kw) -> Event:
        return self.add(EventKind.ACTIVITY, when, activity_id=activity_id, amount=amount, **kw)

    def quest(self, quest_id: str, when: datetime, **kw) -> Event:
        return self.add(EventKind.QUEST_COMPLETED, when, quest_id=quest_id, **kw)

    def checkpoint(self, checkpoint_id: str, when: datetime, **kw) -> Event:
        return self.add(EventKind.CHECKPOINT_REACHED, when, checkpoint_id=checkpoint_id, **kw)

    def freeze(self, day: str, when: datetime, **kw) -> Event:
        return self.add(EventKind.FREEZE_USED, when, frozen_day=date.fromisoformat(day), **kw)

    def undo(self, target: Event, when: datetime, **kw) -> Event:
        return self.add(EventKind.REVERSAL, when, reverses=target.id, **kw)
