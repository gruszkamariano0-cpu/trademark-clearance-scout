from datetime import datetime, timezone

from tmscout.models import MATCH_EXACT, STATUS_LIVE, MarkResult, SourceOutcome, TIER_HIGH
from tmscout.report import render_report
from tmscout.risk import score_results


def test_report_contains_disclaimer_and_sections():
    result = MarkResult(
        mark_text="Acme",
        status=STATUS_LIVE,
        status_raw="Registered",
        owner="Acme Holdings LLC",
        nice_classes=[9],
        filing_date="2019-01-01",
        source="USPTO",
        source_id="123",
        record_url=None,
        match_type=MATCH_EXACT,
        similarity_score=1.0,
    )
    score_results([result], [9])
    checked = SourceOutcome(source="USPTO", checked_programmatically=True, results=[result])
    manual = SourceOutcome(
        source="WIPO Global Brand Database",
        checked_programmatically=False,
        reason="No public API.",
        manual_search_url="https://branddb.wipo.int/en/quicksearch?query=Acme",
        manual_instructions="Enter Acme in the Brand Name field.",
    )

    report = render_report("Acme", [9], [checked, manual], generated_at=datetime.now(timezone.utc))

    assert "automated screening aid, not a legal opinion" in report
    assert "## Summary" in report
    assert "| High | 1 |" in report
    assert "## Results by risk tier" in report
    assert "Acme Holdings LLC" in report
    assert "## Sources NOT checked programmatically (manual step required)" in report
    assert "WIPO Global Brand Database" in report
    assert "https://branddb.wipo.int" in report


def test_report_empty_results_still_valid():
    manual = SourceOutcome(
        source="UK IPO",
        checked_programmatically=False,
        reason="No public API.",
        manual_search_url="https://trademarks.ipo.gov.uk/ipo-tmtext",
        manual_instructions="Search manually.",
    )
    report = render_report("Zephyrfluxx", [9], [manual])
    assert "_No results in this tier._" in report
    assert "| High | 0 |" in report
    assert "| Low | 0 |" in report
