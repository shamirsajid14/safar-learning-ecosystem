import uuid
from datetime import UTC, datetime

from app.models import SignalEvent
from app.scoring.stars_not_clouds import score_stars_not_clouds
from tests.fixtures.stars_not_clouds_events import make_tap


def _tap_with_missing_target(child_id: uuid.UUID) -> SignalEvent:
    return SignalEvent(
        event_id=uuid.uuid4(),
        child_id=child_id,
        session_id=uuid.uuid4(),
        activity_run_id=uuid.uuid4(),
        activity="stars_not_clouds",
        activity_version="1.0.0",
        event_type="tap",
        ts_client=datetime.now(UTC),
        payload={"reaction_ms": 400},
    )


def test_no_taps_returns_no_scores() -> None:
    assert score_stars_not_clouds([], uuid.uuid4()) == []


def test_only_impulse_control_is_scored() -> None:
    child_id = uuid.uuid4()
    events = [make_tap(child_id, "star", 400) for _ in range(10)]

    scores = score_stars_not_clouds(events, child_id)

    assert [s.dimension for s in scores] == ["impulse_control"]
    assert scores[0].score == 100.0


def test_false_alarms_lower_impulse_control_score() -> None:
    child_id = uuid.uuid4()
    events = [make_tap(child_id, "star", 400) for _ in range(5)] + [
        make_tap(child_id, "cloud", 350) for _ in range(5)
    ]

    impulse = score_stars_not_clouds(events, child_id)[0]

    assert impulse.score == 50.0
    assert impulse.evidence["false_alarms"] == 5
    assert impulse.evidence["n_taps"] == 10


def test_one_full_run_sits_at_r0_and_the_repeat_raises_it() -> None:
    # [LIT] r0 .65 at 80 trials: one 80-trial run sits at .65, two runs (160) at ~.79.
    child_id = uuid.uuid4()
    one_run = [make_tap(child_id, "star", 400) for _ in range(80)]
    two_runs = one_run + [make_tap(child_id, "star", 400) for _ in range(80)]

    assert score_stars_not_clouds(one_run, child_id)[0].confidence == 0.65
    assert score_stars_not_clouds(two_runs, child_id)[0].confidence == 0.79


def test_a_short_run_has_low_confidence() -> None:
    child_id = uuid.uuid4()
    events = [make_tap(child_id, "cloud", 400) for _ in range(12)]
    assert score_stars_not_clouds(events, child_id)[0].confidence < 0.5


def test_anticipatory_go_taps_cut_confidence() -> None:
    child_id = uuid.uuid4()
    calm = [make_tap(child_id, "star", 400) for _ in range(80)]
    hasty = [make_tap(child_id, "star", 100) for _ in range(40)] + calm[:40]

    calm_score = score_stars_not_clouds(calm, child_id)[0]
    hasty_score = score_stars_not_clouds(hasty, child_id)[0]

    assert hasty_score.confidence < calm_score.confidence
    assert hasty_score.evidence["confidence_components"]["quality"]["fast_responses"] == 0.5


def test_rt_variability_is_evidence_not_a_score() -> None:
    child_id = uuid.uuid4()
    events = [make_tap(child_id, "star", ms) for ms in (300, 500, 300, 500)]
    impulse = score_stars_not_clouds(events, child_id)[0]
    assert impulse.evidence["go_rt_cv"] is not None


def test_malformed_target_excluded_not_just_from_numerator() -> None:
    child_id = uuid.uuid4()
    events = (
        [make_tap(child_id, "cloud", 350) for _ in range(5)]
        + [make_tap(child_id, "banana", 400) for _ in range(3)]
        + [_tap_with_missing_target(child_id) for _ in range(2)]
    )

    impulse = score_stars_not_clouds(events, child_id)[0]

    assert impulse.score == 0.0
    assert impulse.evidence["n_taps"] == 5


def test_is_baseline_flag_propagates() -> None:
    child_id = uuid.uuid4()
    events = [make_tap(child_id, "star", 400) for _ in range(3)]

    scores = score_stars_not_clouds(events, child_id, is_baseline=True)

    assert all(s.is_baseline for s in scores)


def _trial(child_id: uuid.UUID, trial_type: str, responded: bool) -> SignalEvent:
    return SignalEvent(
        event_id=uuid.uuid4(),
        child_id=child_id,
        session_id=uuid.uuid4(),
        activity_run_id=uuid.uuid4(),
        activity="stars_not_clouds",
        activity_version="2.0.0",
        event_type="response",
        ts_client=datetime.now(UTC),
        payload={
            "trial_type": trial_type,
            "responded": responded,
            "reaction_ms": 400 if responded else None,
        },
    )


def test_v2_scores_d_prime_and_logs_per_trial_rates() -> None:
    child_id = uuid.uuid4()
    events = (
        [_trial(child_id, "go", True) for _ in range(57)]
        + [_trial(child_id, "go", False) for _ in range(3)]
        + [_trial(child_id, "nogo", True) for _ in range(5)]
        + [_trial(child_id, "nogo", False) for _ in range(15)]
    )

    impulse = score_stars_not_clouds(events, child_id)[0]

    assert impulse.evidence["payload_version"] == 2
    assert impulse.evidence["commission_rate"] == 0.25
    assert impulse.evidence["omission_rate"] == 0.05
    assert 0 < impulse.score < 100
    assert impulse.evidence["n_go_trials"] + impulse.evidence["n_nogo_trials"] == 80


def test_v2_never_tapping_does_not_score_high() -> None:
    # The v1 gap: no cloud taps at all looked like perfect impulse control.
    child_id = uuid.uuid4()
    events = [_trial(child_id, "go", False) for _ in range(60)] + [
        _trial(child_id, "nogo", False) for _ in range(20)
    ]
    assert score_stars_not_clouds(events, child_id)[0].score == 0.0


def test_v2_takes_precedence_over_v1_taps() -> None:
    child_id = uuid.uuid4()
    events = [make_tap(child_id, "cloud", 300) for _ in range(5)] + [
        _trial(child_id, "go", True),
        _trial(child_id, "nogo", False),
    ]
    assert score_stars_not_clouds(events, child_id)[0].evidence["payload_version"] == 2
