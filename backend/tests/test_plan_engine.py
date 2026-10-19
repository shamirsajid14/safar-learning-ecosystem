from app.plan_engine.engine import build_plan
from app.plan_engine.rules import Profile
from tests.fixtures.skill_scores import make_score


def test_no_scores_falls_back() -> None:
    result = build_plan(Profile.from_scores([]))

    assert result.modules == {"confidence_builder": 0.5, "focus_attention": 0.5}
    assert result.rules_fired == ["fallback_no_rules_fired"]


def test_low_score_without_confidence_does_not_fire() -> None:
    scores = [make_score("sustained_attention", 20, confidence=0.2)]
    result = build_plan(Profile.from_scores(scores))

    assert result.rules_fired == ["fallback_no_rules_fired"]


def test_single_rule_fires() -> None:
    scores = [make_score("sustained_attention", 20, confidence=0.8)]
    result = build_plan(Profile.from_scores(scores))

    assert result.rules_fired == ["low_attention"]
    assert result.modules == {"focus_attention": 1.0}


def test_confidence_gate_is_inclusive_at_half() -> None:
    # confidence = estimated reliability; .5 exactly clears the gate.
    scores = [make_score("impulse_control", 20, confidence=0.5)]
    assert build_plan(Profile.from_scores(scores)).rules_fired == ["low_attention"]


def test_social_need_fires_on_low_social_problem_solving() -> None:
    scores = [make_score("social_problem_solving", 20, confidence=0.6)]
    result = build_plan(Profile.from_scores(scores))
    assert result.rules_fired == ["social_need"]
    assert result.modules == {"social_emotional": 1.0}


def test_social_need_fires_on_low_emotion_recognition() -> None:
    scores = [make_score("emotion_recognition", 20, confidence=0.6)]
    assert build_plan(Profile.from_scores(scores)).rules_fired == ["social_need"]


def test_social_communication_no_longer_drives_social_need() -> None:
    # Reserved dimension: no week-1 source, and the rule no longer reads it.
    scores = [make_score("social_communication", 5, confidence=0.9)]
    assert build_plan(Profile.from_scores(scores)).rules_fired == ["fallback_no_rules_fired"]


def test_speech_need_never_fires_from_speech_perception() -> None:
    scores = [make_score("speech_perception", 5, confidence=0.9)]
    assert build_plan(Profile.from_scores(scores)).rules_fired == ["fallback_no_rules_fired"]


def test_speech_need_never_fires_from_speech_scores_either() -> None:
    # Even if an articulation/expressive_language score appeared, week-1 speech is
    # capture-only and the rule reads only a human-reviewed concern.
    scores = [
        make_score("articulation", 5, confidence=0.9),
        make_score("expressive_language", 5, confidence=0.9),
    ]
    assert build_plan(Profile.from_scores(scores)).rules_fired == ["fallback_no_rules_fired"]


def test_speech_need_fires_from_a_confirmed_concern() -> None:
    profile = Profile.from_scores([], confirmed_signals={"speech_concern": ["sig-1"]})
    result = build_plan(profile)
    assert result.rules_fired == ["speech_need"]
    assert result.modules == {"speech_language": 1.0}


def test_sensory_need_fires_from_a_confirmed_sensory_signal_only() -> None:
    assert build_plan(
        Profile.from_scores([make_score("sensory_regulation", 5, confidence=0.9)])
    ).rules_fired == ["fallback_no_rules_fired"]

    profile = Profile.from_scores([], confirmed_signals={"sensory_need": ["sig-2"]})
    result = build_plan(profile)
    assert result.rules_fired == ["sensory_need"]
    assert result.modules == {"routine_sensory": 1.0}


def test_top_three_modules_kept_and_normalized() -> None:
    scores = [
        make_score("sustained_attention", 20, confidence=0.8),  # -> focus_attention 1.0
        make_score("self_confidence", 20, confidence=0.8),  # -> confidence_builder 1.0
        make_score("emotion_recognition", 20, confidence=0.8),  # -> social_emotional 1.0
    ]
    profile = Profile.from_scores(
        scores, confirmed_signals={"sensory_need": ["sig-3"]}  # -> routine_sensory 0.5
    )
    result = build_plan(profile)

    # All 4 rules fired (rationale is transparent about this even though one module got trimmed)
    assert set(result.rules_fired) == {
        "low_attention",
        "social_need",
        "confidence_need",
        "sensory_need",
    }
    # Only the top 3 by weight survive; routine_sensory (weight 0.5) is the lowest, so it's dropped
    assert len(result.modules) == 3
    assert "routine_sensory" not in result.modules
    assert abs(sum(result.modules.values()) - 1.0) < 0.01


def test_high_confident_scores_do_not_fire_rules() -> None:
    scores = [
        make_score(dim, 90, confidence=0.9) for dim in ("sustained_attention", "impulse_control")
    ]
    result = build_plan(Profile.from_scores(scores))

    assert result.rules_fired == ["fallback_no_rules_fired"]
