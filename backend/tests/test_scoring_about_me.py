import uuid

from app.models import SignalEvent
from app.scoring.about_me import ITEM_KEYS, score_about_me
from tests.fixtures.events import make_event

# Test-only keying: half the items keyed "a", half reverse-keyed "b".
KEYS = {"puzzle": "a", "new_game": "b", "ask_help": "a", "show_drawing": "b"}


def _item(child_id: uuid.UUID, item_id: str, choice: str) -> SignalEvent:
    return make_event(child_id, "about_me", "response", {"item_id": item_id, "choice": choice})


def test_no_score_until_the_item_set_is_keyed() -> None:
    child_id = uuid.uuid4()
    assert ITEM_KEYS == {}
    assert score_about_me([_item(child_id, "puzzle", "a")], child_id) == []


def test_score_is_share_of_confidence_keyed_choices() -> None:
    child_id = uuid.uuid4()
    events = [
        _item(child_id, "puzzle", "a"),
        _item(child_id, "new_game", "b"),
        _item(child_id, "ask_help", "b"),
        _item(child_id, "show_drawing", "a"),
    ]

    facet = score_about_me(events, child_id, age_band="11_12", item_keys=KEYS)[0]

    assert facet.dimension == "self_confidence"
    assert facet.score == 50.0
    assert facet.evidence["facet"] == "self_perception"
    assert facet.evidence["acquiescence_run"] is False


def test_confidence_is_capped_by_age_band() -> None:
    child_id = uuid.uuid4()
    events = [_item(child_id, k, v) for k, v in KEYS.items()] * 10

    young = score_about_me(events, child_id, age_band="5_7", item_keys=KEYS)[0]
    middle = score_about_me(events, child_id, age_band="8_10", item_keys=KEYS)[0]
    older = score_about_me(events, child_id, age_band="11_12", item_keys=KEYS)[0]
    unknown = score_about_me(events, child_id, age_band=None, item_keys=KEYS)[0]

    assert (young.confidence, middle.confidence, older.confidence) == (0.3, 0.5, 0.7)
    assert unknown.confidence == 0.3


def test_same_side_every_time_halves_confidence() -> None:
    child_id = uuid.uuid4()
    same_side = [_item(child_id, k, "a") for k in KEYS]
    varied = [_item(child_id, k, v) for k, v in KEYS.items()]

    flagged = score_about_me(same_side, child_id, age_band="11_12", item_keys=KEYS)[0]
    clean = score_about_me(varied, child_id, age_band="11_12", item_keys=KEYS)[0]

    assert flagged.evidence["acquiescence_run"] is True
    assert flagged.score == 50.0  # reverse keying keeps a one-sided tapper near the middle
    assert flagged.confidence == round(clean.confidence / 2, 2)
