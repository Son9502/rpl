"""Property tests: recomputing from the log is deterministic and order-independent."""

from datetime import timedelta

from hypothesis import given, settings
from hypothesis import strategies as st

from rpl.engine import Rules, compute_state
from tests.sample import TZ, Log, local, sample_catalog

CATALOG = sample_catalog()
RULES = Rules()
START = local("2027-01-01", "06:00")

action = st.one_of(
    st.tuples(
        st.just("activity"), st.sampled_from(["guitar", "run", "issues"]), st.integers(1, 180)
    ),
    st.tuples(
        st.just("quest"), st.sampled_from(["practice", "portfolio", "bike", "tidy"]), st.just(0)
    ),
    st.tuples(st.just("checkpoint"), st.sampled_from(["cp1", "cp2"]), st.just(0)),
    st.tuples(st.just("undo"), st.just(""), st.integers(0, 50)),
    st.tuples(st.just("retry"), st.just(""), st.integers(0, 50)),
)


@st.composite
def logs(draw):
    log = Log()
    for kind, ref, n in draw(st.lists(action, max_size=40)):
        when = START + timedelta(minutes=draw(st.integers(0, 60 * 24 * 10)))
        if kind == "activity":
            log.activity(ref, n, when)
        elif kind == "quest":
            log.quest(ref, when)
        elif kind == "checkpoint":
            log.checkpoint(ref, when)
        elif log.events:
            target = log.events[n % len(log.events)]
            if kind == "undo":
                log.undo(target, when)
            else:  # a retried write reuses an existing idempotency key
                log.quest("bike", when, key=target.idempotency_key)
    return log.events


def compute(events):
    return compute_state(events, CATALOG, RULES, tz=TZ, as_of=START + timedelta(days=11))


@settings(max_examples=200)
@given(logs(), st.randoms(use_true_random=False))
def test_input_order_does_not_matter(events, rng):
    shuffled = list(events)
    rng.shuffle(shuffled)
    assert compute(events) == compute(shuffled)


@settings(max_examples=200)
@given(logs())
def test_totals_match_awards(events):
    s = compute(events)
    assert s.total_xp == sum(a.xp for a in s.awards.values())
    assert s.total_xp == s.level.total_xp
    assert sum(sk.xp for sk in s.skills.values()) <= s.total_xp
    assert all(a.xp >= 0 for a in s.awards.values())
    # Every event is accounted for exactly once.
    reversals = {e.id for e in events if e.reverses is not None and e.id not in s.rejected}
    accounted = set(s.awards) | set(s.rejected) | s.reversed | reversals
    assert accounted == {e.id for e in events}


@settings(max_examples=100)
@given(logs())
def test_reversing_everything_leaves_zero_xp(events):
    log = Log()
    log.events = list(events)
    state = compute(events)
    for event_id in state.awards:
        target = next(e for e in events if e.id == event_id)
        log.add("reversal", START + timedelta(days=10, hours=23), reverses=target.id)
    after = compute(log.events)
    # Reversing an awarded event can let a previously rejected one through
    # (e.g. a retry of an undone quest), so repeat until nothing is awarded.
    for _ in range(5):
        if not after.awards:
            break
        for event_id in after.awards:
            log.add("reversal", START + timedelta(days=10, hours=23), reverses=event_id)
        after = compute(log.events)
    assert after.total_xp == 0
