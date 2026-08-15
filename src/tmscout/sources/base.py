"""Shared adapter interface + HTTP helpers.

Design principle: a source adapter must NEVER raise out of `search()`.
Any failure — missing credentials, network error, HTTP error, unexpected
response shape — is caught and turned into a `SourceOutcome` with
`checked_programmatically=False` and a clear `reason`, so one flaky API
never crashes the whole run and the report always tells the user exactly
what happened.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from abc import ABC, abstractmethod

import requests

from tmscout.config import Config
from tmscout.models import SourceOutcome

logger = logging.getLogger("tmscout")


class SourceError(Exception):
    """Raised internally by adapters; always caught by `run_adapter`."""


class SourceAdapter(ABC):
    name: str

    def __init__(self, config: Config):
        self.config = config
        self.session = requests.Session()

    @abstractmethod
    def search(self, mark: str, classes: list[int]) -> SourceOutcome:
        """Search this source for `mark` in `classes`.

        Must catch its own exceptions and return a SourceOutcome with
        checked_programmatically=False + reason on any failure, rather
        than raising.
        """
        raise NotImplementedError

    # -- shared HTTP helper -------------------------------------------------

    def _request_json(
        self,
        method: str,
        url: str,
        *,
        headers: dict | None = None,
        params: dict | None = None,
        data: dict | None = None,
        json_body: dict | None = None,
    ) -> dict:
        """GET/POST with timeout, bounded retries, and on-disk caching.

        Raises SourceError on any failure — callers should catch this and
        degrade to a manual-search outcome rather than letting it escape.
        """
        cache_key = self._cache_key(method, url, params, data, json_body)
        cached = self._read_cache(cache_key)
        if cached is not None:
            return cached

        last_error: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            try:
                response = self.session.request(
                    method,
                    url,
                    headers=headers,
                    params=params,
                    data=data,
                    json=json_body,
                    timeout=self.config.request_timeout_seconds,
                )
            except requests.RequestException as exc:
                last_error = exc
                logger.warning("%s: request error on attempt %d: %s", self.name, attempt + 1, exc)
                time.sleep(min(2**attempt, 8))
                continue

            if response.status_code == 429 or response.status_code >= 500:
                retry_after = response.headers.get("Retry-After")
                wait = float(retry_after) if retry_after else min(2**attempt, 8)
                last_error = SourceError(
                    f"HTTP {response.status_code} from {url}: {response.text[:200]}"
                )
                logger.warning(
                    "%s: retryable HTTP %d on attempt %d, waiting %.1fs",
                    self.name,
                    response.status_code,
                    attempt + 1,
                    wait,
                )
                time.sleep(wait)
                continue

            if not response.ok:
                raise SourceError(
                    f"HTTP {response.status_code} from {url}: {response.text[:200]}"
                )

            try:
                payload = response.json()
            except ValueError as exc:
                raise SourceError(f"Non-JSON response from {url}: {exc}") from exc

            self._write_cache(cache_key, payload)
            return payload

        raise SourceError(f"Exhausted retries calling {url}: {last_error}")

    # -- tiny file cache, gitignored, off by config flag --------------------

    def _cache_key(self, method, url, params, data, json_body) -> str:
        raw = json.dumps(
            {"m": method, "u": url, "p": params, "d": data, "j": json_body}, sort_keys=True
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _cache_path(self, cache_key: str) -> str:
        return os.path.join(self.config.cache_dir, f"{self.name.lower()}-{cache_key}.json")

    def _read_cache(self, cache_key: str) -> dict | None:
        if not self.config.cache_enabled:
            return None
        path = self._cache_path(cache_key)
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def _write_cache(self, cache_key: str, payload: dict) -> None:
        if not self.config.cache_enabled:
            return
        os.makedirs(self.config.cache_dir, exist_ok=True)
        path = self._cache_path(cache_key)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f)
        except OSError:
            pass


def run_adapter(adapter: SourceAdapter, mark: str, classes: list[int]) -> SourceOutcome:
    """Run one adapter's search(), guaranteeing a SourceOutcome is returned."""
    try:
        return adapter.search(mark, classes)
    except Exception as exc:  # noqa: BLE001 - deliberate: never let one source kill the run
        logger.exception("%s: unexpected failure", adapter.name)
        return SourceOutcome(
            source=adapter.name,
            checked_programmatically=False,
            reason=f"Unexpected error while querying {adapter.name}: {exc}",
        )
