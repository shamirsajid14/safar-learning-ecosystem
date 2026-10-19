import uuid

import pytest

from app.scoring.common import (
    ReferenceReliability,
    completion_factor,
    d_prime,
    d_prime_score,
    fast_response_factor,
    reliability_confidence,
    spearman_brown,
)
from tests.fixtures.events import make_event

REF = ReferenceReliability(r0=0.5, n0=10, source="test", cap=0.85)


@pytest.mark.parametrize(
    ("r0", "m", "expected"),
    # The report's own [CALC] figures: .50 -> .67 (x2), .75 (x3); .60 -> .75 (x2).
    [(0.5, 2, 0.667), (0.5, 3, 0.75), (0.6, 2, 0.75), (0.5, 1, 0.5)],
)
def test_spearman_brown_matches_report_figures(r0: float, m: float, expected: float) -> None:
    assert round(spearman_brown(r0, m), 3) == expected


def test_fewer_trials_than_reference_lowers_reliability() -> None:
    assert spearman_brown(0.6, 0.5) < 0.6
    assert spearman_brown(0.6, 0) == 0.0


def test_confidence_at_reference_trial_count_equals_r0() -> None:
    confidence, components = reliability_confidence(10, REF)
    assert confidence == 0.5
    assert components["spearman_brown"] == 0.5
    assert components["quality_product"] == 1.0


def test_confidence_is_capped() -> None:
    confidence, components = reliability_confidence(1000, REF)
    assert confidence == 0.85
    assert components["spearman_brown"] > 0.85


def test_quality_factors_multiply_and_are_all_stored() -> None:
    confidence, components = reliability_confidence(
        20, REF, quality={"completion": 0.5, "fast_responses": 0.8}
    )
    assert confidence == round(0.667 * 0.4, 2)
    assert components["quality"] == {"completion": 0.5, "fast_responses": 0.8}
    assert components["quality_product"] == 0.4
    for key in ("r0", "n0", "reference", "n_trials", "cap", "confidence"):
        assert key in components


def test_quality_factor_out_of_range_is_rejected() -> None:
    with pytest.raises(ValueError):
        reliability_confidence(10, REF, quality={"completion": 1.5})


def test_reference_reliability_validates_r0() -> None:
    with pytest.raises(ValueError):
        ReferenceReliability(r0=1.0, n0=10, source="bad")


def test_fast_response_factor() -> None:
    assert fast_response_factor([100, 400, 500, None]) == pytest.approx(2 / 3)
    assert fast_response_factor([]) == 1.0


def test_completion_factor_uses_trials_remaining_on_quit() -> None:
    child_id = uuid.uuid4()
    events = [make_event(child_id, "x", "quit", {"trials_remaining": 30})]
    assert completion_factor(events, 10) == 0.25
    # A quit without trials_remaining costs nothing (still a comfort signal, rule #5).
    assert completion_factor([make_event(child_id, "x", "quit")], 10) == 1.0


def test_d_prime_is_zero_at_chance_and_finite_at_extremes() -> None:
    assert d_prime(10, 20, 10, 20) == pytest.approx(0.0)
    perfect = d_prime(20, 20, 0, 20)
    assert 3 < perfect < 5


def test_d_prime_score_anchors() -> None:
    assert d_prime_score(0.0) == 0.0
    assert d_prime_score(-1.0) == 0.0
    assert d_prime_score(1.5) == 50.0
    assert d_prime_score(4.0) == 100.0
