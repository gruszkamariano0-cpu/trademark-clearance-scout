"""UK IPO trade mark search — manual step required, by design.

Research confirmed there is no general-purpose public REST search API for
UK trade marks today (a bulk-data API has only been announced for a future
rollout). The public search UI at trademarks.ipo.gov.uk is a web form with
no documented query-string API, so this adapter never automates it — it
always returns a manual-search outcome with the exact steps to run the
same search by hand.
"""

from __future__ import annotations

from tmscout.config import Config
from tmscout.models import SourceOutcome

NAME = "UK IPO"
BASE_URL = "https://trademarks.ipo.gov.uk/ipo-tmtext"


def search(config: Config, mark: str, classes: list[int]) -> SourceOutcome:
    classes_str = ", ".join(str(c) for c in classes)
    return SourceOutcome(
        source=NAME,
        checked_programmatically=False,
        reason=(
            "UK IPO does not currently offer a public REST API for trade mark search "
            "(a bulk-data API has only been announced, not yet available); the public search "
            "UI is a web form with no documented URL-parameter API."
        ),
        manual_search_url=BASE_URL,
        manual_instructions=(
            f'Go to {BASE_URL}, enter "{mark}" as the search term, choose the "Similar" search '
            f"type (catches spelling/phonetic variants), and filter results to Nice class(es) "
            f"{classes_str}."
        ),
    )
