"""Derive player state from the activity log.

`compute_state` is a pure function: the same events, catalog, rules, time zone and
`as_of` always give the same state, whatever order the events are passed in.

Replay, in order of (occurred_at, id):
1. Events after `as_of` are ignored.
2. Only the first event per idempotency key counts; later ones are rejected.
3. Reversals are resolved: each may undo one earlier, non-reversal event, once.
4. The remaining events are scored; ones that break a game rule are rejected.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime, tzinfo

from rpl.engine.levels import LevelProgress, progress
from rpl.engine.models import Catalog, Event, EventKind, QuestType
from rpl.engine.rules import Rules
from rpl.engine.streaks import StreakState, compute_streak
from rpl.engine.xp import activity_xp, split_xp


@dataclass(frozen=True, slots=True)
class Award:
    xp: int
    skills: Mapping[str, int]
    day: date


@dataclass(frozen=True, slots=True)
class SkillState:
    xp: int
    level: LevelProgress
    unlocked: bool


@dataclass(frozen=True)
class PlayerState:
    total_xp: int
    level: LevelProgress
    skills: Mapping[str, SkillState]
    streak: StreakState
    xp_today: int
    quest_completions: Mapping[str, int]
    completed_today: frozenset[str]
    checkpoints_reached: frozenset[str]
    awards: Mapping[str, Award]
    rejected: Mapping[str, str]
    reversed: frozenset[str]


def _local_day(moment: datetime, tz: tzinfo) -> date:
    return moment.astimezone(tz).date()


def compute_state(
    events: Iterable[Event],
    catalog: Catalog,
    rules: Rules,
    *,
    tz: tzinfo,
    as_of: datetime,
) -> PlayerState:
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")

    ordered = sorted(
        (e for e in events if e.occurred_at <= as_of), key=lambda e: (e.occurred_at, e.id)
    )
    ids = [e.id for e in ordered]
    if len(ids) != len(set(ids)):
        raise ValueError("event ids must be unique")

    rejected: dict[str, str] = {}

    # Idempotency: the first event per key wins.
    seen_keys: dict[str, str] = {}
    accepted: list[Event] = []
    for event in ordered:
        first = seen_keys.setdefault(event.idempotency_key, event.id)
        if first != event.id:
            rejected[event.id] = f"duplicate of {first}"
        else:
            accepted.append(event)

    # Reversals.
    by_id = {e.id: e for e in accepted}
    reversed_ids: set[str] = set()
    for event in accepted:
        if event.kind is not EventKind.REVERSAL:
            continue
        target = by_id.get(event.reverses)  # type: ignore[arg-type]
        if target is None:
            rejected[event.id] = f"reverses unknown event {event.reverses}"
        elif target.kind is EventKind.REVERSAL:
            rejected[event.id] = "a reversal cannot be reversed"
        elif target.id in reversed_ids:
            rejected[event.id] = f"{target.id} is already reversed"
        else:
            reversed_ids.add(target.id)

    # Scoring.
    awards: dict[str, Award] = {}
    active_days: set[date] = set()
    frozen_days: set[date] = set()
    amount_today: dict[tuple[date, str], float] = defaultdict(float)
    activity_xp_today: dict[tuple[date, str], int] = defaultdict(int)
    quest_completions: dict[str, int] = defaultdict(int)
    quest_days: dict[str, set[date]] = defaultdict(set)
    reached: set[str] = set()

    def award(event: Event, day: date, xp: int, weights: Mapping[str, float]) -> None:
        awards[event.id] = Award(xp=xp, skills=split_xp(xp, weights), day=day)

    for event in accepted:
        if event.kind is EventKind.REVERSAL or event.id in reversed_ids:
            continue
        day = _local_day(event.occurred_at, tz)

        if event.kind is EventKind.ACTIVITY:
            activity = catalog.activities.get(event.activity_id)  # type: ignore[arg-type]
            if activity is None:
                rejected[event.id] = f"unknown activity {event.activity_id}"
                continue
            key = (day, activity.id)
            xp = activity_xp(
                activity,
                event.amount,  # type: ignore[arg-type]
                amount_before=amount_today[key],
                xp_before=activity_xp_today[key],
                rules=rules,
            )
            amount_today[key] += event.amount  # type: ignore[operator]
            activity_xp_today[key] += xp
            award(event, day, xp, activity.skills)
            active_days.add(day)

        elif event.kind is EventKind.QUEST_COMPLETED:
            quest = catalog.quests.get(event.quest_id)  # type: ignore[arg-type]
            if quest is None:
                rejected[event.id] = f"unknown quest {event.quest_id}"
                continue
            if quest.type is QuestType.DAILY:
                if day in quest_days[quest.id]:
                    rejected[event.id] = f"daily quest {quest.id} already completed on {day}"
                    continue
            elif not quest.repeatable and quest_completions[quest.id]:
                rejected[event.id] = f"quest {quest.id} already completed"
                continue
            quest_completions[quest.id] += 1
            quest_days[quest.id].add(day)
            award(event, day, quest.reward, quest.skills)
            active_days.add(day)

        elif event.kind is EventKind.CHECKPOINT_REACHED:
            cp = catalog.checkpoints.get(event.checkpoint_id)  # type: ignore[arg-type]
            if cp is None:
                rejected[event.id] = f"unknown checkpoint {event.checkpoint_id}"
                continue
            if cp.id in reached:
                rejected[event.id] = f"checkpoint {cp.id} already reached"
                continue
            missing = [
                c.id
                for c in catalog.checkpoints_for(cp.quest_id)
                if c.order < cp.order and c.id not in reached
            ]
            if missing:
                rejected[event.id] = f"checkpoint {cp.id} needs {', '.join(missing)} first"
                continue
            reached.add(cp.id)
            xp = int(cp.reward * rules.checkpoint_multiplier + 0.5)
            award(event, day, xp, catalog.quests[cp.quest_id].skills)
            active_days.add(day)

        elif event.kind is EventKind.FREEZE_USED:
            if event.frozen_day in frozen_days:
                rejected[event.id] = f"{event.frozen_day} is already frozen"
                continue
            frozen_days.add(event.frozen_day)  # type: ignore[arg-type]
            awards[event.id] = Award(xp=0, skills={}, day=day)

    # Totals.
    total_xp = sum(a.xp for a in awards.values())
    skill_xp: dict[str, int] = {skill_id: 0 for skill_id in catalog.skills}
    for a in awards.values():
        for skill_id, xp in a.skills.items():
            skill_xp[skill_id] = skill_xp.get(skill_id, 0) + xp
    skill_levels = {s: progress(xp, rules.skill_curve) for s, xp in skill_xp.items()}
    skills = {
        s: SkillState(
            xp=skill_xp[s],
            level=skill_levels[s],
            unlocked=all(
                skill_levels.get(req) is not None and skill_levels[req].level >= lvl
                for req, lvl in (catalog.skills[s].requires.items() if s in catalog.skills else ())
            ),
        )
        for s in skill_xp
    }

    today = _local_day(as_of, tz)
    return PlayerState(
        total_xp=total_xp,
        level=progress(total_xp, rules.player_curve),
        skills=skills,
        streak=compute_streak(active_days, frozen_days, today),
        xp_today=sum(a.xp for a in awards.values() if a.day == today),
        quest_completions=dict(quest_completions),
        completed_today=frozenset(q for q, days in quest_days.items() if today in days),
        checkpoints_reached=frozenset(reached),
        awards=awards,
        rejected=rejected,
        reversed=frozenset(reversed_ids),
    )
