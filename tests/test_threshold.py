from matching.matcher import Pair, match
from tests.test_filter import person


def fixed_scorer(scores, default=0.1):
    """Return a scorer that gives each pair the score from `scores`."""
    def scorer(participants, pairs):
        return [Pair(a_id, b_id, scores.get((a_id, b_id), default))
                for a_id, b_id in pairs]
    return scorer


FOUR_PEOPLE = [person(1), person(2), person(3), person(4)]
SCORES = {(1, 2): 0.9, (3, 4): 0.2}


def test_pair_below_threshold_is_not_created():
    result = match([person(1), person(2)], fixed_scorer({(1, 2): 0.3}),
                   min_score=0.5)
    assert result.pairs == []
    assert sorted(result.unmatched) == [1, 2]


def test_pair_equal_to_threshold_is_kept():
    result = match([person(1), person(2)], fixed_scorer({(1, 2): 0.5}),
                   min_score=0.5)
    assert result.pairs == [Pair(1, 2, 0.5)]


def test_people_with_only_low_scores_stay_unmatched():
    result = match(FOUR_PEOPLE, fixed_scorer(SCORES), min_score=0.5)
    assert result.pairs == [Pair(1, 2, 0.9)]
    assert sorted(result.unmatched) == [3, 4]


def test_without_threshold_everyone_is_matched():
    result = match(FOUR_PEOPLE, fixed_scorer(SCORES))
    assert set(result.pairs) == {Pair(1, 2, 0.9), Pair(3, 4, 0.2)}
    assert result.unmatched == []


def test_threshold_is_recorded():
    result = match(FOUR_PEOPLE, fixed_scorer(SCORES), min_score=0.5)
    assert result.min_score == 0.5
    assert match(FOUR_PEOPLE, fixed_scorer(SCORES)).min_score is None
