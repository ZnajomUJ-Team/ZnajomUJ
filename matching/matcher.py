from dataclasses import dataclass
from itertools import combinations
import rustworkx as rx

SCORE_SCALE = 1000000

@dataclass(frozen=True)
class Pair:
    a_id: int
    b_id: int
    score: float

ALGORITHM = "max_weight_matching v1"

@dataclass(frozen=True)
class MatchResult:
    pairs: list[Pair]
    unmatched: list[int]
    scorer: str
    algorithm: str
    min_score: float | None

def is_allowed(a, b):
    """Return True if a and b meet each other's hard criteria."""
    
    # age: each person must be within the other's preferred range
    if not (b.preferred_age_min <= a.age <= b.preferred_age_max):
        return False
    if not (a.preferred_age_min <= b.age <= a.preferred_age_max):
        return False

    # gender: "other" matches only the preference "any"
    if b.preferred_gender != "any" and a.gender != b.preferred_gender:
        return False
    if a.preferred_gender != "any" and b.gender != a.preferred_gender:
        return False

    # faculty: if either wants another faculty, they must differ
    if (a.other_faculty_only or b.other_faculty_only) and a.faculty == b.faculty:
        return False

    return True

def allowed_pairs(participants):
    """Return the list of pairs (a_id, b_id) that pass the hard filter."""
    pairs = []
    for a, b in combinations(participants, 2):
        if is_allowed(a, b):
            pairs.append((a.id,b.id))
    return pairs


def select_pairs(scored_pairs):
    """Choose pairs: first as many participants as possible,
    then the highest sum of scores.

    Returns a list of Pair objects. Each participant appears in at most one pair.
    """
    graph = rx.PyGraph()
    node_of = {}  # participant id -> node index in the graph
    for pair in scored_pairs:
        for person_id in (pair.a_id, pair.b_id):
            if person_id not in node_of:
                node_of[person_id] = graph.add_node(person_id)
        graph.add_edge(node_of[pair.a_id], node_of[pair.b_id], pair)

    matching = rx.max_weight_matching(
        graph,
        max_cardinality=True,
        weight_fn=lambda pair: int(pair.score * SCORE_SCALE),
    )

    chosen = []
    for u, v in matching:
        pair = graph.get_edge_data(u, v)
        chosen.append(Pair(a_id=min(pair.a_id, pair.b_id),
                           b_id=max(pair.a_id, pair.b_id),
                           score=pair.score))
    return chosen


def match(participants, scorer, scorer_name=None, min_score=None):
    """Match participants into pairs.

    participants: list of Participant
    scorer: function (participants, pairs) -> list of Pair, one per pair,
        each with a score from 0 to 1. pairs are (a_id, b_id) tuples
        that passed the hard filter.
        It is provided from outside (random scorer in tests, language model later).
    scorer_name: text describing the scorer, e.g. model name and revision
        min_score: pairs with a lower score are not created, or None for no threshold

    Returns MatchResult with the chosen pairs, the ids of unmatched participants
    and the names of the scorer and the algorithm used.
    """
    if scorer_name is None: 
        scorer_name = scorer.__name__
    
    pairs = allowed_pairs(participants)
    scored_pairs = scorer(participants, pairs)
    if min_score is not None:
        scored_pairs = [pair for pair in scored_pairs if pair.score >= min_score]
    chosen = select_pairs(scored_pairs)

    matched_ids = set()
    for pair in chosen:
        matched_ids.add(pair.a_id)
        matched_ids.add(pair.b_id)
    unmatched = [p.id for p in participants if p.id not in matched_ids]

    return MatchResult(pairs=chosen, unmatched=unmatched, scorer=scorer_name, algorithm=ALGORITHM, min_score=min_score)
