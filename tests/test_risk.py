from tmscout.models import (
    MATCH_CLOSE_VARIANT,
    MATCH_EXACT,
    MATCH_PHONETIC,
    STATUS_DEAD,
    STATUS_LIVE,
    STATUS_PENDING,
    TIER_HIGH,
    TIER_LOW,
    TIER_MEDIUM,
    MarkResult,
)
from tmscout.risk import classify_risk


def make_result(**overrides) -> MarkResult:
    defaults = dict(
        mark_text="Acme",
        status=STATUS_LIVE,
        status_raw="Registered",
        owner="Acme Holdings LLC",
        nice_classes=[9],
        filing_date="2019-01-01",
        source="USPTO",
        source_id="123",
        record_url=None,
        match_type=MATCH_EXACT,
        similarity_score=1.0,
    )
    defaults.update(overrides)
    return MarkResult(**defaults)


def test_high_risk_exact_live_same_class():
    result = make_result()
    tier, rationale = classify_risk(result, requested_classes=[9])
    assert tier == TIER_HIGH
    assert "Class 9" in rationale


def test_medium_risk_close_variant_same_class():
    result = make_result(match_type=MATCH_CLOSE_VARIANT, similarity_score=0.85)
    tier, _ = classify_risk(result, requested_classes=[9])
    assert tier == TIER_MEDIUM


def test_medium_risk_exact_match_unrelated_class():
    result = make_result(nice_classes=[25])
    tier, _ = classify_risk(result, requested_classes=[9])
    assert tier == TIER_MEDIUM


def test_medium_risk_exact_match_pending_status():
    result = make_result(status=STATUS_PENDING, status_raw="Pending")
    tier, _ = classify_risk(result, requested_classes=[9])
    assert tier == TIER_MEDIUM


def test_low_risk_phonetic_match_only():
    result = make_result(match_type=MATCH_PHONETIC, similarity_score=0.5)
    tier, _ = classify_risk(result, requested_classes=[9])
    assert tier == TIER_LOW


def test_low_risk_dead_status_even_if_exact_same_class():
    result = make_result(status=STATUS_DEAD, status_raw="Cancelled")
    tier, _ = classify_risk(result, requested_classes=[9])
    assert tier == TIER_LOW


def test_low_risk_close_variant_unrelated_class():
    result = make_result(match_type=MATCH_CLOSE_VARIANT, similarity_score=0.85, nice_classes=[25])
    tier, _ = classify_risk(result, requested_classes=[9])
    assert tier == TIER_LOW


def test_rationale_mentions_requested_classes():
    result = make_result()
    _, rationale = classify_risk(result, requested_classes=[9, 42])
    assert "9, 42" in rationale
