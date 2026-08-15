"""Synthetic offline demo data.

Used by `--demo` mode so the full pipeline (search -> similarity -> risk
tiering -> report) can be exercised deterministically without network
access or API keys. All names below are placeholders ("Acme", "ExampleCo")
and this data is clearly synthetic — it does not represent any real
trademark register.
"""

from __future__ import annotations

from tmscout.models import MarkResult, SourceOutcome
from tmscout.similarity import classify_match

# A small fake "register" per source. Deliberately includes records meant
# to land in each of the three risk tiers when searched for "Acme" in
# classes [9, 42], plus a couple of totally unrelated records so a made-up
# query mark comes back clean.
_MOCK_REGISTER = {
    "USPTO (demo)": [
        {
            "mark_text": "Acme",
            "status_raw": "Registered",
            "owner": "Acme Holdings LLC",
            "nice_classes": [9],
            "filing_date": "2019-03-11",
            "source_id": "88123456",
            "record_url": None,
        },
        {
            "mark_text": "Acme",
            "status_raw": "Cancelled",
            "owner": "Old Acme Traders Inc",
            "nice_classes": [25],
            "filing_date": "2001-07-02",
            "source_id": "76001234",
            "record_url": None,
        },
        {
            "mark_text": "Acmee Software",
            "status_raw": "Live",
            "owner": "Acmee Software Corp",
            "nice_classes": [9, 42],
            "filing_date": "2022-01-15",
            "source_id": "97555111",
            "record_url": None,
        },
        {
            "mark_text": "Akme",
            "status_raw": "Abandoned",
            "owner": "Random Ventures LLC",
            "nice_classes": [9],
            "filing_date": "2010-05-20",
            "source_id": "77999888",
            "record_url": None,
        },
        {
            "mark_text": "ExampleCo",
            "status_raw": "Live",
            "owner": "ExampleCo Inc",
            "nice_classes": [35],
            "filing_date": "2020-09-01",
            "source_id": "90111222",
            "record_url": None,
        },
    ],
    "EUIPO (demo)": [
        {
            "mark_text": "Acme",
            "status_raw": "Opposition pending",
            "owner": "Acme Europe SE",
            "nice_classes": [9],
            "filing_date": "2023-11-30",
            "source_id": "018123456",
            "record_url": None,
        },
        {
            "mark_text": "ExampleCo Labs",
            "status_raw": "Registered",
            "owner": "ExampleCo Labs GmbH",
            "nice_classes": [42],
            "filing_date": "2018-02-14",
            "source_id": "015999000",
            "record_url": None,
        },
    ],
}

_STATUS_MAP = {
    "registered": "live",
    "live": "live",
    "opposition pending": "opposed",
    "cancelled": "dead",
    "abandoned": "dead",
}


def _normalize_status(raw: str) -> str:
    return _STATUS_MAP.get(raw.lower(), "unknown")


def build_demo_outcomes(mark: str, classes: list[int]) -> list[SourceOutcome]:
    outcomes = []
    for source_name, records in _MOCK_REGISTER.items():
        results: list[MarkResult] = []
        for record in records:
            match = classify_match(mark, record["mark_text"])
            if match is None:
                continue
            match_type, score = match
            results.append(
                MarkResult(
                    mark_text=record["mark_text"],
                    status=_normalize_status(record["status_raw"]),
                    status_raw=record["status_raw"],
                    owner=record["owner"],
                    nice_classes=record["nice_classes"],
                    filing_date=record["filing_date"],
                    source=source_name,
                    source_id=record["source_id"],
                    record_url=record["record_url"],
                    match_type=match_type,
                    similarity_score=score,
                )
            )
        outcomes.append(
            SourceOutcome(source=source_name, checked_programmatically=True, results=results)
        )
    return outcomes
