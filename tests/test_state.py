from datetime import UTC, datetime

import pytest

from rpl.engine import Event, EventKind
from tests.sample import local


def test_empty_log(state_of):
    s = state_of([], as_of=local("2027-01-01"))
    assert s.total_xp == 0
    assert s.level.level == 1
    assert s.skills["music"].xp == 0
    assert s.streak.current == 0


def test_a_day_of_activity(log, state_of):
    log.activity("guitar", 45, local("2027-01-01", "08:00"))
    log.activity("run", 30, local("2027-01-01", "18:00"))
    log.quest("practice", local("2027-01-01", "08:30"))
    s = state_of(log.events)
    assert s.total_xp == 30 + 20 + 15
    assert s.xp_today == 65
    assert s.skills["music"].xp == 24 + 15
    assert s.skills["discipline"].xp == 6
    assert s.skills["fitness"].xp == 20
    assert s.streak.current == 1 and s.streak.active_today
    assert s.completed_today == {"practice"}


def test_diminishing_returns_apply_per_activity_per_day(log, state_of):
    log.activity("guitar", 120, local("2027-01-01", "08:00"))
    log.activity("guitar", 60, local("2027-01-01", "20:00"))
    log.activity("guitar", 60, local("2027-01-02", "08:00"))
    s = state_of(log.events)
    assert [s.awards[e.id].xp for e in log.events] == [80, 20, 40]


def test_duplicate_idempotency_key_counts_once(log, state_of):
    log.quest("portfolio", local("2027-01-01", "09:00"), key="k1")
    dup = log.quest("portfolio", local("2027-01-01", "09:01"), key="k1")
    s = state_of(log.events)
    assert s.total_xp == 300
    assert s.rejected[dup.id] == "duplicate of e001"


def test_non_repeatable_quest_completes_once(log, state_of):
    log.quest("bike", local("2027-01-01"))
    again = log.quest("bike", local("2027-01-02"))
    s = state_of(log.events)
    assert s.quest_completions["bike"] == 1
    assert "already completed" in s.rejected[again.id]


def test_repeatable_quest_can_repeat(log, state_of):
    log.quest("tidy", local("2027-01-01"))
    log.quest("tidy", local("2027-01-01", "13:00"))
    assert state_of(log.events).quest_completions["tidy"] == 2


def test_daily_quest_once_per_day(log, state_of):
    log.quest("practice", local("2027-01-01", "08:00"))
    same_day = log.quest("practice", local("2027-01-01", "20:00"))
    log.quest("practice", local("2027-01-02", "08:00"))
    s = state_of(log.events)
    assert s.quest_completions["practice"] == 2
    assert same_day.id in s.rejected


def test_undo_adds_a_reversal(log, state_of):
    run = log.activity("run", 30, local("2027-01-01", "08:00"))
    log.undo(run, local("2027-01-01", "08:05"))
    s = state_of(log.events)
    assert s.total_xp == 0
    assert s.reversed == {run.id}
    assert not s.streak.active_today


def test_undo_frees_the_quest_for_completion_again(log, state_of):
    first = log.quest("bike", local("2027-01-01", "08:00"))
    log.undo(first, local("2027-01-01", "08:05"))
    log.quest("bike", local("2027-01-01", "09:00"))
    assert state_of(log.events).total_xp == 50


def test_bad_reversals_are_rejected(log, state_of):
    run = log.activity("run", 30, local("2027-01-01", "08:00"))
    undo = log.undo(run, local("2027-01-01", "08:05"))
    twice = log.undo(run, local("2027-01-01", "08:06"))
    meta = log.undo(undo, local("2027-01-01", "08:07"))
    ghost = log.add(EventKind.REVERSAL, local("2027-01-01", "08:08"), reverses="nope")
    s = state_of(log.events)
    assert "already reversed" in s.rejected[twice.id]
    assert "cannot be reversed" in s.rejected[meta.id]
    assert "unknown event" in s.rejected[ghost.id]
    assert s.total_xp == 0


def test_checkpoints_in_order_with_bonus(log, state_of):
    early = log.checkpoint("cp2", local("2027-01-01", "08:00"))
    log.checkpoint("cp1", local("2027-01-01", "09:00"))
    log.checkpoint("cp2", local("2027-01-01", "10:00"))
    s = state_of(log.events)
    assert "needs cp1 first" in s.rejected[early.id]
    assert s.checkpoints_reached == {"cp1", "cp2"}
    assert s.total_xp == 150 + 150
    assert s.skills["coding"].xp == 300


def test_reversing_an_earlier_checkpoint_invalidates_later_ones(log, state_of):
    cp1 = log.checkpoint("cp1", local("2027-01-01", "09:00"))
    cp2 = log.checkpoint("cp2", local("2027-01-01", "10:00"))
    log.undo(cp1, local("2027-01-01", "11:00"))
    s = state_of(log.events)
    assert s.total_xp == 0
    assert cp2.id in s.rejected


def test_unknown_references_are_rejected(log, state_of):
    a = log.activity("juggling", 10, local("2027-01-01"))
    q = log.quest("moon", local("2027-01-01"))
    c = log.checkpoint("cp9", local("2027-01-01"))
    s = state_of(log.events)
    assert set(s.rejected) == {a.id, q.id, c.id}


def test_days_use_the_player_time_zone(log, state_of):
    # 11:30 PM in Los Angeles on Jan 1 is already Jan 2 in UTC.
    log.activity("run", 15, local("2027-01-01", "23:30"))
    s = state_of(log.events, as_of=local("2027-01-01", "23:59:59"))
    assert s.streak.active_today
    assert s.xp_today == 10


def test_streak_across_days_with_a_freeze(log, state_of):
    log.activity("run", 15, local("2027-01-01"))
    log.freeze("2027-01-02", local("2027-01-02", "21:00"))
    log.activity("run", 15, local("2027-01-03"))
    s = state_of(log.events)
    assert s.streak.current == 2


def test_the_same_day_cannot_be_frozen_twice(log, state_of):
    log.freeze("2027-01-02", local("2027-01-02"))
    again = log.freeze("2027-01-02", local("2027-01-02", "13:00"))
    assert again.id in state_of(log.events).rejected


def test_events_after_as_of_are_ignored(log, state_of):
    log.activity("run", 15, local("2027-01-01"))
    log.activity("run", 15, local("2027-01-05"))
    assert state_of(log.events, as_of=local("2027-01-02")).total_xp == 10


def test_skill_unlocks_when_prerequisites_are_met(log, state_of):
    assert not state_of([], as_of=local("2027-01-01")).skills["composing"].unlocked
    log.activity("guitar", 300, local("2027-01-01"))  # 80 + 60 = 140 XP, 112 to music
    log.activity("guitar", 120, local("2027-01-02"))  # 80 XP, 64 to music → 176
    s = state_of(log.events)
    assert s.skills["music"].level.level == 2
    assert s.skills["composing"].unlocked


def test_player_levels_up(log, state_of):
    log.quest("portfolio", local("2027-01-01"))
    s = state_of(log.events)
    assert (s.level.level, s.level.xp_into_level) == (2, 200)


def test_naive_as_of_is_an_error(state_of):
    with pytest.raises(ValueError):
        state_of([], as_of=datetime(2027, 1, 1))


def test_duplicate_event_ids_are_an_error(state_of):
    when = datetime(2027, 1, 1, tzinfo=UTC)
    e = Event("x", EventKind.ACTIVITY, when, "k1", activity_id="run", amount=15)
    f = Event("x", EventKind.ACTIVITY, when, "k2", activity_id="run", amount=15)
    with pytest.raises(ValueError, match="unique"):
        state_of([e, f])


@pytest.mark.parametrize(
    "fields",
    [
        {"kind": EventKind.ACTIVITY, "activity_id": "run"},
        {"kind": EventKind.QUEST_COMPLETED},
        {"kind": EventKind.REVERSAL},
        {"kind": EventKind.ACTIVITY, "activity_id": "run", "amount": 0},
    ],
)
def test_malformed_events_raise(fields):
    with pytest.raises(ValueError):
        Event(id="x", occurred_at=datetime(2027, 1, 1, tzinfo=UTC), idempotency_key="k", **fields)


def test_naive_event_time_raises():
    with pytest.raises(ValueError, match="timezone-aware"):
        Event("x", EventKind.QUEST_COMPLETED, datetime(2027, 1, 1), "k", quest_id="bike")
