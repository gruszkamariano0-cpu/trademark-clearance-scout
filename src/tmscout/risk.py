"""Transparent, rule-based risk-tier classification.

Every rule is evaluated top-to-bottom; the first one that matches wins.
Each result also gets a plain-English rationale string built from the
actual conditions that were true, so nobody has to trust the tier label
blindly.

Nice-class overlap here is intentionally a simple binary check — "does the
result share at least one class number with the requested classes" — not
an attempt to model official "coordinated class" relationships. That's a
known simplification; see the README limitations section.
"""

from __future__ import annotations

from tmscout.models import (
    MATCH_CLOSE_VARIANT,
    MATCH_EXACT,
    MATCH_PHONETIC,
    STATUS_DEAD,
    STATUS_LIVE,
    STATUS_OPPOSED,
    STATUS_PENDING,
    STATUS_UNKNOWN,
    MarkResult,
    TIER_HIGH,
    TIER_LOW,
    TIER_MEDIUM,
)

_STATUS_LABEL = {
    STATUS_LIVE: "live/registered",
    STATUS_PENDING: "pending",
    STATUS_OPPOSED: "opposed",
    STATUS_DEAD: "dead/abandoned/cancelled",
    STATUS_UNKNOWN: "status unknown",
}

_MATCH_LABEL = {
    MATCH_EXACT: "Exact text match",
    MATCH_CLOSE_VARIANT: "Close spelling/variant match",
    MATCH_PHONETIC: "Loose phonetic-only match",
}


def class_overlap(result_classes: list[int], requested_classes: list[int]) -> bool:
    return bool(set(result_classes) & set(requested_classes))


def classify_risk(result: MarkResult, requested_classes: list[int]) -> tuple[str, str]:
    """Return (tier, rationale) for a single result."""
    same_class = class_overlap(result.nice_classes, requested_classes)
    status = result.status
    match_type = result.match_type

    classes_str = ", ".join(str(c) for c in result.nice_classes) or "unspecified"
    requested_str = ", ".join(str(c) for c in requested_classes)
    class_clause = (
        f"Class {classes_str} — overlaps requested class(es) {requested_str}"
        if same_class
        else f"Class {classes_str} — no overlap with requested class(es) {requested_str}"
    )
    match_clause = f"{_MATCH_LABEL[match_type]} ({result.similarity_score:.0%} text similarity)"
    status_clause = f"Status: {_STATUS_LABEL.get(status, status).upper()} ({result.status_raw})"

    is_near_exact = match_type == MATCH_EXACT
    is_live = status == STATUS_LIVE
    is_pending_or_opposed = status in (STATUS_PENDING, STATUS_OPPOSED)

    if is_near_exact and is_live and same_class:
        tier = TIER_HIGH
        why = "exact/near-exact match, live/registered, same class as query"
    elif match_type == MATCH_CLOSE_VARIANT and same_class:
        tier = TIER_MEDIUM
        why = "close variant match in an overlapping class"
    elif is_near_exact and not same_class:
        tier = TIER_MEDIUM
        why = "exact match, but in an unrelated class"
    elif is_near_exact and same_class and is_pending_or_opposed:
        tier = TIER_MEDIUM
        why = "exact match in the requested class, but status is pending/opposed"
    else:
        tier = TIER_LOW
        why = "loose/phonetic match, unrelated class, and/or dead/abandoned status"

    rationale = f"{match_clause} · {status_clause} · {class_clause} → {tier} risk ({why})"
    return tier, rationale


def score_results(results: list[MarkResult], requested_classes: list[int]) -> list[MarkResult]:
    """Assign risk_tier/rationale in place and return the same list."""
    for result in results:
        tier, rationale = classify_risk(result, requested_classes)
        result.risk_tier = tier
        result.rationale = rationale
    return results
