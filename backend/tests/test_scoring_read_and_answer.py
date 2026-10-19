import uuid

import pytest

from app.models import SignalEvent
from app.scoring.read_and_answer import score_read_and_answer
from tests.fixtures.events import make_event


def _probe(child_id: uuid.UUID, level: str) -> SignalEvent:
    return make_event(
        child_id, "read_and_answer", "response", {"phase": "decoding_probe", "level": level}
    )


def _passage(child_id: uuid.UUID, correct: bool, ms: int = 3000) -> SignalEvent:
    return make_event(
        child_id,
        "read_and_answer",
        "response",
        {"phase": "passage", "correct": correct, "time_on_task_ms": ms},
    )


def test_no_events_returns_no_scores() -> None:
    assert score_read_and_answer([], uuid.uuid4()) == []


@pytest.mark.parametrize("level", ["none", "letter", "word"])
def test_below_sentence_level_is_insufficient_evidence_not_a_low_score(level: str) -> None:
    child_id = uuid.uuid4()
    events = [_probe(child_id, level), _passage(child_id, False)]
    assert score_read_and_answer(events, child_id) == []


def test_no_probe_means_no_score() -> None:
    child_id = uuid.uuid4()
    assert score_read_and_answer([_passage(child_id, True)], child_id) == []


def test_reader_gets_a_reading_comprehension_score() -> None:
    child_id = uuid.uuid4()
    events = [
        _probe(child_id, "word"),
        _probe(child_id, "sentence"),
        _passage(child_id, True, 2000),
        _passage(child_id, False, 4000),
    ]

    reading = score_read_and_answer(events, child_id)[0]

    assert reading.dimension == "reading_comprehension"
    assert reading.score == 50.0
    assert reading.evidence["decoding_level"] == "sentence"
    assert reading.evidence["avg_time_on_task_ms"] == 3000.0
