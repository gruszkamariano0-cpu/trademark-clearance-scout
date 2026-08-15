"""Environment/credential configuration.

Reads from real environment variables and, if present, a local `.env` file
(never committed — see .gitignore). No credentials are ever hardcoded here.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()  # no-op if there is no .env file


@dataclass(frozen=True)
class Config:
    uspto_api_key: str | None
    uspto_search_base_url: str
    uspto_tsdr_base_url: str

    euipo_client_id: str | None
    euipo_client_secret: str | None
    euipo_base_url: str
    euipo_auth_url: str

    request_timeout_seconds: float
    max_retries: int
    cache_enabled: bool
    cache_dir: str
    output_dir: str


def load_config() -> Config:
    return Config(
        uspto_api_key=os.getenv("USPTO_API_KEY") or None,
        # Overridable in case USPTO moves/renames the endpoint after this
        # tool was written — see README for how to verify/update this.
        uspto_search_base_url=os.getenv(
            "USPTO_SEARCH_BASE_URL", "https://api.uspto.gov/trademarks/v1"
        ),
        uspto_tsdr_base_url=os.getenv(
            "USPTO_TSDR_BASE_URL", "https://tsdrapi.uspto.gov/ts/cd/casestatus"
        ),
        euipo_client_id=os.getenv("EUIPO_CLIENT_ID") or None,
        euipo_client_secret=os.getenv("EUIPO_CLIENT_SECRET") or None,
        euipo_base_url=os.getenv(
            "EUIPO_BASE_URL", "https://api.euipo.europa.eu/trademark-search/v1"
        ),
        euipo_auth_url=os.getenv(
            "EUIPO_AUTH_URL", "https://auth.euipo.europa.eu/oidc/accessToken"
        ),
        request_timeout_seconds=float(os.getenv("TMSCOUT_TIMEOUT_SECONDS", "15")),
        max_retries=int(os.getenv("TMSCOUT_MAX_RETRIES", "2")),
        cache_enabled=os.getenv("TMSCOUT_CACHE_ENABLED", "true").lower() != "false",
        cache_dir=os.getenv("TMSCOUT_CACHE_DIR", "cache"),
        output_dir=os.getenv("TMSCOUT_OUTPUT_DIR", "output"),
    )
