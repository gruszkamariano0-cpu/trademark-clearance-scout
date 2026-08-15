"""Optional USPTO TSDR (Trademark Status & Document Retrieval) helper.

TSDR is real, stable, and well documented, but it looks up a *specific*
application/registration by serial or registration number — it does not do
free-text search. It is not wired into the main search pipeline (which
needs to search by mark text), but is provided here as an opt-in enrichment
utility: if you already have a serial/registration number (e.g. from a
USPTO search result) and want to double-check its current status directly
against TSDR, call `lookup_status`.

Docs: https://tsdr.uspto.gov (see "TSDR API" links); API key registration
at https://my.uspto.gov/.
"""

from __future__ import annotations

import logging

from tmscout.config import Config
from tmscout.sources.base import SourceAdapter, SourceError

logger = logging.getLogger("tmscout")


class TSDRClient(SourceAdapter):
    name = "USPTO-TSDR"

    def search(self, mark, classes):  # pragma: no cover - not used for text search
        raise NotImplementedError("TSDR looks up by serial/registration number, not by mark text.")

    def lookup_status(self, serial_or_registration_number: str) -> dict | None:
        """Best-effort status lookup. Returns None on any failure."""
        if not self.config.uspto_api_key:
            logger.info("TSDR lookup skipped: no USPTO_API_KEY configured.")
            return None
        try:
            return self._request_json(
                "GET",
                f"{self.config.uspto_tsdr_base_url}/sn{serial_or_registration_number}/info.json",
                headers={"USPTO-API-KEY": self.config.uspto_api_key, "Accept": "application/json"},
            )
        except SourceError as exc:
            logger.warning("TSDR lookup failed for %s: %s", serial_or_registration_number, exc)
            return None


def build_client(config: Config) -> TSDRClient:
    return TSDRClient(config)
