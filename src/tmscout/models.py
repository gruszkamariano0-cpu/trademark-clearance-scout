"""Shared data structures used across the tool."""

from __future__ import annotations

from dataclasses import dataclass, field


# Normalized status buckets. Every source adapter maps whatever status
# vocabulary its API uses onto one of these before a MarkResult is created.
STATUS_LIVE = "live"
STATUS_PENDING = "pending"
STATUS_OPPOSED = "opposed"
STATUS_DEAD = "dead"
STATUS_UNKNOWN = "unknown"

# Higher weight = more concerning from a clearance-risk standpoint.
STATUS_WEIGHT = {
    STATUS_LIVE: 3,
    STATUS_OPPOSED: 2,
    STATUS_PENDING: 2,
    STATUS_DEAD: 1,
    STATUS_UNKNOWN: 0,
}

MATCH_EXACT = "exact"
MATCH_CLOSE_VARIANT = "close_variant"
MATCH_PHONETIC = "phonetic"

# Higher weight = textually closer to the query mark.
MATCH_WEIGHT = {
    MATCH_EXACT: 3,
    MATCH_CLOSE_VARIANT: 2,
    MATCH_PHONETIC: 1,
}

TIER_HIGH = "High"
TIER_MEDIUM = "Medium"
TIER_LOW = "Low"


@dataclass
class MarkResult:
    """A single candidate mark found in a searchable data source."""

    mark_text: str
    status: str  # one of STATUS_* above (normalized)
    status_raw: str  # original status string from the source, for context
    owner: str
    nice_classes: list[int]
    filing_date: str | None
    source: str  # human-readable source name, e.g. "USPTO"
    source_id: str | None  # serial/application/registration number, if any
    record_url: str | None  # deep link to the record, if the source has one
    match_type: str  # MATCH_* above
    similarity_score: float  # 0.0-1.0 normalized text similarity

    # Populated by risk.py after the result is created.
    risk_tier: str = ""
    rationale: str = ""


@dataclass
class SourceOutcome:
    """What happened when the tool tried to consult one data source."""

    source: str
    checked_programmatically: bool
    results: list[MarkResult] = field(default_factory=list)
    reason: str | None = None  # why not checked, if checked_programmatically is False
    manual_search_url: str | None = None
    manual_instructions: str | None = None
