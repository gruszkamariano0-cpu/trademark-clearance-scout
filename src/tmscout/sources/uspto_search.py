"""USPTO trademark text search.

Uses USPTO's Open Data Portal trademark search API (registration + API key
via https://my.uspto.gov/ — see README). The exact endpoint path/response
schema below reflects the best publicly documented shape at the time this
tool was written; USPTO has changed trademark-search infrastructure before
(TESS -> tmsearch.uspto.gov in Nov 2023) and could again. If the endpoint
has moved, every call here fails closed: `search()` catches it and reports
USPTO as "manual step required" with a link to the live search UI, rather
than crashing or silently skipping the source. If you hit that fallback,
check https://data.uspto.gov/apis for the current path and set
USPTO_SEARCH_BASE_URL accordingly.
"""

from __future__ import annotations

import logging
from urllib.parse import quote

from tmscout.models import STATUS_DEAD, STATUS_LIVE, STATUS_OPPOSED, STATUS_PENDING, STATUS_UNKNOWN, MarkResult, SourceOutcome
from tmscout.similarity import classify_match
from tmscout.sources.base import SourceAdapter, SourceError

logger = logging.getLogger("tmscout")

MANUAL_URL_TEMPLATE = "https://tmsearch.uspto.gov/search/search-information?query={query}"

_STATUS_KEYWORDS = {
    STATUS_LIVE: ("live", "registered", "active"),
    STATUS_PENDING: ("pending", "new application", "published", "allowed"),
    STATUS_OPPOSED: ("opposition", "opposed"),
    STATUS_DEAD: ("dead", "cancelled", "canceled", "abandoned", "expired"),
}


def _normalize_status(raw: str | None) -> str:
    if not raw:
        return STATUS_UNKNOWN
    lowered = raw.lower()
    for bucket, keywords in _STATUS_KEYWORDS.items():
        if any(k in lowered for k in keywords):
            return bucket
    return STATUS_UNKNOWN


class USPTOSearchAdapter(SourceAdapter):
    name = "USPTO"

    def search(self, mark: str, classes: list[int]) -> SourceOutcome:
        manual_url = MANUAL_URL_TEMPLATE.format(query=quote(mark))
        manual_instructions = (
            f"Go to {manual_url} (or https://tmsearch.uspto.gov/) and search for "
            f'"{mark}"; filter to international class(es) {", ".join(str(c) for c in classes)}.'
        )

        if not self.config.uspto_api_key:
            return SourceOutcome(
                source=self.name,
                checked_programmatically=False,
                reason="No USPTO_API_KEY configured (register at https://my.uspto.gov/).",
                manual_search_url=manual_url,
                manual_instructions=manual_instructions,
            )

        try:
            payload = self._request_json(
                "GET",
                f"{self.config.uspto_search_base_url}/search",
                headers={
                    "X-API-KEY": self.config.uspto_api_key,
                    "Accept": "application/json",
                },
                params={"q": mark, "rows": 50},
            )
        except SourceError as exc:
            logger.warning("USPTO search failed, falling back to manual: %s", exc)
            return SourceOutcome(
                source=self.name,
                checked_programmatically=False,
                reason=f"USPTO search API call failed: {exc}",
                manual_search_url=manual_url,
                manual_instructions=manual_instructions,
            )

        try:
            records = self._parse_records(payload)
        except (KeyError, TypeError, ValueError) as exc:
            logger.warning("USPTO response shape unexpected, falling back to manual: %s", exc)
            return SourceOutcome(
                source=self.name,
                checked_programmatically=False,
                reason=(
                    "USPTO search API returned an unexpected response shape "
                    f"(possible schema change): {exc}"
                ),
                manual_search_url=manual_url,
                manual_instructions=manual_instructions,
            )

        results: list[MarkResult] = []
        for record in records:
            match = classify_match(mark, record["mark_text"])
            if match is None:
                continue
            match_type, score = match
            results.append(
                MarkResult(
                    mark_text=record["mark_text"],
                    status=_normalize_status(record.get("status_raw")),
                    status_raw=record.get("status_raw") or "unknown",
                    owner=record.get("owner") or "unknown",
                    nice_classes=record.get("nice_classes") or [],
                    filing_date=record.get("filing_date"),
                    source=self.name,
                    source_id=record.get("serial_number"),
                    record_url=record.get("record_url"),
                    match_type=match_type,
                    similarity_score=score,
                )
            )

        return SourceOutcome(source=self.name, checked_programmatically=True, results=results)

    @staticmethod
    def _parse_records(payload: dict) -> list[dict]:
        """Normalize the search response into a flat list of record dicts.

        Tries a couple of plausible top-level keys since the exact schema
        wasn't independently verifiable when this was written.
        """
        items = payload.get("results") or payload.get("items") or payload.get("data") or []
        records = []
        for item in items:
            records.append(
                {
                    "mark_text": item.get("markText") or item.get("mark") or item.get("wordmark"),
                    "status_raw": item.get("status") or item.get("statusDescription"),
                    "owner": item.get("owner") or item.get("ownerName"),
                    "nice_classes": [
                        int(c)
                        for c in (item.get("classes") or item.get("niceClasses") or [])
                        if str(c).isdigit()
                    ],
                    "filing_date": item.get("filingDate"),
                    "serial_number": item.get("serialNumber") or item.get("applicationNumber"),
                    "record_url": item.get("recordUrl"),
                }
            )
        # Drop entries with no usable mark text rather than crashing on them.
        return [r for r in records if r["mark_text"]]
