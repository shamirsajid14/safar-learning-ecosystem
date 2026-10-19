import uuid

from app.models import SignalEvent
from app.scoring.watch_the_pond import score_watch_the_pond
from tests.fixtures.events import make_event


def _response(
    child_id: uuid.UUID,
    bucket: int,
    correct: bool,
    distractor: bool = False,
    run: uuid.UUID | None = None,
) -> SignalEvent:
    return make_event(
        child_id,
        "watch_the_pond",
        "response",
        {"time_bucket": bucket, "correct": correct, "distractor": distractor},
        activity_run_id=run,
    )


def test_no_valid_responses_returns_no_scores() -> None:
    assert score_watch_the_pond([], uuid.uuid4()) == []


def test_perfect_accuracy_scores_100() -> None:
    child_id = uuid.uuid4()
    scores = score_watch_the_pond([_response(child_id, i, True) for i in range(10)], child_id)

    assert scores[0].dimension == "sustained_attention"
    assert scores[0].score == 100.0


def test_score_uses_clean_trials_only_and_distractor_cost_is_evidence() -> None:
    child_id = uuid.uuid4()
    clean = [_response(child_id, i, True) for i in range(9)]
    distracted = [_response(child_id, 9, False, distractor=True)]

    pond = score_watch_the_pond(clean + distracted, child_id)[0]

    assert pond.score == 100.0
    assert pond.evidence["n_clean_trials"] == 9
    assert pond.evidence["n_distractor_trials"] == 1
    assert pond.evidence["distractor_cost"] == 100.0


def test_no_distractor_trials_means_no_distractor_cost() -> None:
    child_id = uuid.uuid4()
    pond = score_watch_the_pond([_response(child_id, i, True) for i in range(4)], child_id)[0]
    assert pond.evidence["distractor_cost"] is None


def test_fading_attention_is_exploratory_not_scored() -> None:
    # A first-half vs second-half decrement rests on too few targets at this length, so
    # it is logged but does not move the 0-100 score.
    child_id = uuid.uuid4()
    run = uuid.uuid4()
    fading = [_response(child_id, i, i < 5, run=run) for i in range(10)]
    rising = [_response(child_id, i, i >= 5, run=run) for i in range(10)]

    fading_score = score_watch_the_pond(fading, child_id)[0]
    rising_score = score_watch_the_pond(rising, child_id)[0]

    assert fading_score.score == rising_score.score == 50.0
    assert fading_score.evidence["exploratory_half_decrement"] == 100.0


def test_two_runs_pool_into_higher_confidence() -> None:
    child_id = uuid.uuid4()
    run_1, run_2 = uuid.uuid4(), uuid.uuid4()
    day_2 = [_response(child_id, i, True, run=run_1) for i in range(80)]
    day_6 = [_response(child_id, i, True, run=run_2) for i in range(80)]

    one = score_watch_the_pond(day_2, child_id)[0]
    both = score_watch_the_pond(day_2 + day_6, child_id)[0]

    assert one.confidence == 0.65
    assert both.confidence > one.confidence
    assert both.evidence["n_runs"] == 2


def _trial(
    child_id: uuid.UUID, trial_type: str, responded: bool, distractor: bool = False
) -> SignalEvent:
    return make_event(
        child_id,
        "watch_the_pond",
        "response",
        {
            "trial_type": trial_type,
            "responded": responded,
            "distractor": distractor,
            "time_bucket": 0,
        },
    )


def test_v2_derives_correctness_and_scores_d_prime() -> None:
    child_id = uuid.uuid4()
    events = (
        [_trial(child_id, "target", True) for _ in range(15)]
        + [_trial(child_id, "target", False) for _ in range(5)]
        + [_trial(child_id, "nontarget", False) for _ in range(60)]
        + [_trial(child_id, "target", False, distractor=True) for _ in range(4)]
    )

    pond = score_watch_the_pond(events, child_id)[0]

    assert pond.evidence["payload_version"] == 2
    assert pond.evidence["omission_rate"] == 0.25
    assert pond.evidence["commission_rate"] == 0.0
    assert pond.evidence["n_clean_trials"] == 80
    assert pond.evidence["distractor_accuracy"] == 0.0
    assert 0 < pond.score <= 100


def test_v2_responding_to_everything_scores_zero() -> None:
    child_id = uuid.uuid4()
    events = [_trial(child_id, "target", True) for _ in range(20)] + [
        _trial(child_id, "nontarget", True) for _ in range(60)
    ]
    assert score_watch_the_pond(events, child_id)[0].score == 0.0
