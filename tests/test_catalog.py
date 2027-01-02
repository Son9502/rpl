import pytest

from rpl.engine import (
    Activity,
    Catalog,
    CatalogError,
    Checkpoint,
    Quest,
    QuestType,
    Rules,
    Skill,
    Unit,
    validate_catalog,
)


def problems(**parts) -> list[str]:
    parts.setdefault("skills", [Skill("music", "Music")])
    with pytest.raises(CatalogError) as err:
        validate_catalog(Catalog.build(**parts), Rules())
    return err.value.problems


def test_duplicate_ids_are_rejected():
    with pytest.raises(CatalogError, match="duplicate skill id 'music'"):
        Catalog.build(skills=[Skill("music", "Music"), Skill("music", "Music 2")])


def test_weights_must_sum_to_one():
    found = problems(activities=[Activity("g", "G", Unit.MINUTES, 10, {"music": 0.5})])
    assert any("sum to 0.5" in p for p in found)


def test_unknown_skill_is_reported():
    found = problems(activities=[Activity("g", "G", Unit.MINUTES, 10, {"art": 1})])
    assert any("unknown skill 'art'" in p for p in found)


def test_activity_needs_skills():
    found = problems(activities=[Activity("g", "G", Unit.MINUTES, 10, {})])
    assert any("no skills" in p for p in found)


def test_quest_reward_must_fit_its_type():
    found = problems(quests=[Quest("q", "Q", QuestType.DAILY, 500)])
    assert any("outside the daily range 10–25" in p for p in found)


def test_checkpoints_need_a_known_quest_and_unique_order():
    found = problems(
        quests=[Quest("q", "Q", QuestType.MAIN, 300)],
        checkpoints=[
            Checkpoint("a", "q", 1, 10),
            Checkpoint("b", "q", 1, 10),
            Checkpoint("c", "nope", 1, 10),
        ],
    )
    assert any("two checkpoints with order 1" in p for p in found)
    assert any("unknown quest 'nope'" in p for p in found)


def test_all_problems_are_reported_together():
    found = problems(
        skills=[Skill("music", "Music", requires={"theory": 1})],
        quests=[Quest("q", "Q", QuestType.SIDE, 5)],
    )
    assert len(found) == 2


def test_sample_catalog_is_valid(catalog):
    assert "guitar" in catalog.activities
