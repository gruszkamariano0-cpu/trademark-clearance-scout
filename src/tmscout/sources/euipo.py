"""EUIPO (EU trademarks) search via the eSearch Plus REST API.

OAuth2 client-credentials flow: register a free Client ID/Secret at
https://dev.euipo.europa.eu/, then set EUIPO_CLIENT_ID / EUIPO_CLIENT_SECRET.

As with the USPTO adapter, the exact endpoint path/response schema below
reflects the best publicly documented shape at the time this tool was
written and could not be independently re-verified from this environment.
Any failure (auth, network, schema drift) degrades cleanly to a manual
search entry rather than crashing — see sources/base.py.
"""

from __future__ import annotations

import logging
import time
from urllib.parse import quote

from tmscout.models import STATUS_DEAD, STATUS_LIVE, STATUS_OPPOSED, STATUS_PENDING, STATUS_UNKNOWN, MarkResult, SourceOutcome
from tmscout.similarity import classify_match
from tmscout.sources.base import SourceAdapter, SourceError

logger = logging.getLogger("tmscout")

MANUAL_URL_TEMPLATE = "https://euipo.europa.eu/eSearch/#details/trademarks/results?query={query}"

_STATUS_KEYWORDS = {
    STATUS_LIVE: ("registered", "live"),
    STATUS_PENDING: ("pending", "filed", "application"),
    STATUS_OPPOSED: ("opposition", "opposed"),
    STATUS_DEAD: ("expired", "withdrawn", "cancelled", "canceled", "refused", "ended"),
}


def _normalize_status(raw: str | None) -> str:
    if not raw:
        return STATUS_UNKNOWN
    lowered = raw.lower()
    for bucket, keywords in _STATUS_KEYWORDS.items():
        if any(k in lowered for k in keywords):
            return bucket
    return STATUS_UNKNOWN


class EUIPOAdapter(SourceAdapter):
    name = "EUIPO"

    def __init__(self, config):
        super().__init__(config)
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    def _get_token(self) -> str:
        if self._token and time.time() < self._token_expires_at:
            return self._token

        payload = self._request_json(
            "POST",
            self.config.euipo_auth_url,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "grant_type": "client_credentials",
                "client_id": self.config.euipo_client_id,
                "client_secret": self.config.euipo_client_secret,
                "scope": "uid",
            },
        )
        token = payload.get("access_token")
        if not token:
            raise SourceError("EUIPO auth response did not include an access_token.")
        self._token = token
        self._token_expires_at = time.time() + float(payload.get("expires_in", 300)) - 30
        return token

    def search(self, mark: str, classes: list[int]) -> SourceOutcome:
        manual_url = MANUAL_URL_TEMPLATE.format(query=quote(mark))
        manual_instructions = (
            f"Go to https://euipo.europa.eu/eSearch/ and search the trade mark name field for "
            f'"{mark}"; filter to Nice class(es) {", ".join(str(c) for c in classes)}.'
        )

        if not (self.config.euipo_client_id and self.config.euipo_client_secret):
            return SourceOutcome(
                source=self.name,
                checked_programmatically=False,
                reason=(
                    "No EUIPO_CLIENT_ID/EUIPO_CLIENT_SECRET configured "
                    "(register at https://dev.euipo.europa.eu/)."
                ),
                manual_search_url=manual_url,
                manual_instructions=manual_instructions,
            )

        try:
            token = self._get_token()
            payload = self._request_json(
                "GET",
                f"{self.config.euipo_base_url}/trademarks/search",
                headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
                params={"query": f"wordMarkSpecification.verbalElement=={mark}*", "size": 50},
            )
        except SourceError as exc:
            logger.warning("EUIPO search failed, falling back to manual: %s", exc)
            return SourceOutcome(
                source=self.name,
                checked_programmatically=False,
                reason=f"EUIPO search API call failed: {exc}",
                manual_search_url=manual_url,
                manual_instructions=manual_instructions,
            )

        try:
            records = self._parse_records(payload)
        except (KeyError, TypeError, ValueError) as exc:
            logger.warning("EUIPO response shape unexpected, falling back to manual: %s", exc)
            return SourceOutcome(
                source=self.name,
                checked_programmatically=False,
                reason=(
                    "EUIPO search API returned an unexpected response shape "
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
                    source_id=record.get("application_number"),
                    record_url=record.get("record_url"),
                    match_type=match_type,
                    similarity_score=score,
                )
            )

        return SourceOutcome(source=self.name, checked_programmatically=True, results=results)

    @staticmethod
    def _parse_records(payload: dict) -> list[dict]:
        items = payload.get("results") or payload.get("trademarks") or payload.get("content") or []
        records = []
        for item in items:
            word_mark = (item.get("wordMarkSpecification") or {}).get("verbalElement")
            classes = []
            for nc in item.get("niceClasses") or item.get("classes") or []:
                if isinstance(nc, dict):
                    value = nc.get("classNumber") or nc.get("value")
                else:
                    value = nc
                if value is not None and str(value).isdigit():
                    classes.append(int(value))
            records.append(
                {
                    "mark_text": word_mark or item.get("markText"),
                    "status_raw": item.get("status"),
                    "owner": item.get("applicantName") or item.get("owner"),
                    "nice_classes": classes,
                    "filing_date": item.get("filingDate") or item.get("applicationDate"),
                    "application_number": item.get("applicationNumber"),
                    "record_url": item.get("detailUrl"),
                }
            )
        return [r for r in records if r["mark_text"]]
