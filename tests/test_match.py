from matching.generator import generate_participants
from matching.matcher import ALGORITHM, is_allowed, match
from matching.scoring import random_scorer
from tests.test_filter import person


def test_every_participant_exactly_once():
    participants = generate_participants(100, seed=1)
    result = match(participants, random_scorer)
    ids = list(result.unmatched)
    for pair in result.pairs:
        ids.append(pair.a_id)
        ids.append(pair.b_id)
    assert sorted(ids) == sorted(p.id for p in participants)


def test_chosen_pairs_pass_the_filter():
    participants = generate_participants(100, seed=1)
    result = match(participants, random_scorer)
    by_id = {p.id: p for p in participants}
    for pair in result.pairs:
        assert is_allowed(by_id[pair.a_id], by_id[pair.b_id])


def test_scorer_name_defaults_to_function_name():
    participants = generate_participants(10, seed=1)
    result = match(participants, random_scorer)
    assert result.scorer == "random_scorer"


def test_scorer_name_can_be_given():
    participants = generate_participants(10, seed=1)
    result = match(participants, random_scorer, scorer_name="test")
    assert result.scorer == "test"


def test_algorithm_is_recorded():
    participants = generate_participants(10, seed=1)
    result = match(participants, random_scorer)
    assert result.algorithm == ALGORITHM


def test_person_without_allowed_pair_is_unmatched():
    participants = [
        person(1, age=20, age_min=18, age_max=22),
        person(2, age=29, age_min=18, age_max=22),
    ]
    result = match(participants, random_scorer)
    assert result.pairs == []
    assert sorted(result.unmatched) == [1, 2]
