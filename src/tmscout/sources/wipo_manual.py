"""WIPO Global Brand Database — manual step required, by design.

Research confirmed the Brand DB API is gated to IP offices with a signed
collaboration agreement with WIPO and is not available to third-party
tools; the public web UI is CAPTCHA-hardened. Per this project's rules
around bot-detected sites, this adapter never touches branddb.wipo.int
programmatically — it always returns a manual-search outcome with a direct
link and the exact fields to fill in.
"""

from __future__ import annotations

from urllib.parse import quote

from tmscout.config import Config
from tmscout.models import SourceOutcome

NAME = "WIPO Global Brand Database"
BASE_URL = "https://branddb.wipo.int/en/quicksearch"


def search(config: Config, mark: str, classes: list[int]) -> SourceOutcome:
    classes_str = ", ".join(str(c) for c in classes)
    return SourceOutcome(
        source=NAME,
        checked_programmatically=False,
        reason=(
            "WIPO Global Brand Database has no public search API — the Brand DB API is "
            "restricted to IP offices with a collaboration agreement, and the public web UI "
            "is protected by CAPTCHA/bot-detection, which this tool will not attempt to bypass."
        ),
        manual_search_url=f"{BASE_URL}?query={quote(mark)}",
        manual_instructions=(
            f"Go to {BASE_URL}, open the Brand tab, enter \"{mark}\" in the Brand Name field, "
            f"then use the Class tab to filter to Nice class(es) {classes_str}."
        ),
    )
