"""Command-line entrypoint."""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
from datetime import datetime, timezone

from tmscout.config import load_config
from tmscout.demo_data import build_demo_outcomes
from tmscout.models import SourceOutcome
from tmscout.report import render_report
from tmscout.risk import score_results
from tmscout.sources import ukipo_manual, wipo_manual
from tmscout.sources.base import run_adapter
from tmscout.sources.euipo import EUIPOAdapter
from tmscout.sources.uspto_search import USPTOSearchAdapter


def _parse_classes(raw: str) -> list[int]:
    classes = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if not part.isdigit():
            raise argparse.ArgumentTypeError(f"Invalid Nice class number: {part!r}")
        classes.append(int(part))
    if not classes:
        raise argparse.ArgumentTypeError("At least one Nice class number is required.")
    return classes


def _slugify(mark: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", mark.lower()).strip("-")
    return slug or "mark"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tmscout",
        description=(
            "Trademark similarity-search and risk-categorization aid for pre-filing "
            "clearance research. Not a legal opinion."
        ),
    )
    parser.add_argument("--mark", help="Proposed mark name to search for, e.g. \"Toggler\".")
    parser.add_argument(
        "--classes",
        help="Comma-separated Nice classification number(s), e.g. \"9,42\".",
    )
    parser.add_argument("--output", help="Output Markdown file path (default: output/<slug>.md).")
    parser.add_argument(
        "--demo",
        action="store_true",
        help=(
            "Run against bundled synthetic demo data instead of live APIs "
            '(no network/API keys required). Defaults --mark to "Acme" and '
            '--classes to "9,42" if not given.'
        ),
    )
    parser.add_argument(
        "--log-level", default="WARNING", choices=["DEBUG", "INFO", "WARNING", "ERROR"]
    )
    return parser


def run(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(level=getattr(logging, args.log_level), format="%(levelname)s %(name)s: %(message)s")

    mark = args.mark
    classes_raw = args.classes
    if args.demo:
        mark = mark or "Acme"
        classes_raw = classes_raw or "9,42"
    if not mark:
        parser.error("--mark is required (or use --demo for a default).")
    if not classes_raw:
        parser.error("--classes is required (or use --demo for a default).")

    try:
        classes = _parse_classes(classes_raw)
    except argparse.ArgumentTypeError as exc:
        parser.error(str(exc))
        return 2  # unreachable, parser.error exits

    config = load_config()

    outcomes: list[SourceOutcome]
    if args.demo:
        outcomes = build_demo_outcomes(mark, classes)
    else:
        adapters = [USPTOSearchAdapter(config), EUIPOAdapter(config)]
        outcomes = [run_adapter(adapter, mark, classes) for adapter in adapters]

    # WIPO and UK IPO are always manual-only, demo or not — they have no
    # public search API to fall back to in the first place.
    outcomes.append(wipo_manual.search(config, mark, classes))
    outcomes.append(ukipo_manual.search(config, mark, classes))

    for outcome in outcomes:
        score_results(outcome.results, classes)

    report_md = render_report(mark, classes, outcomes, generated_at=datetime.now(timezone.utc))

    output_path = args.output
    if not output_path:
        os.makedirs(config.output_dir, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        output_path = os.path.join(config.output_dir, f"{_slugify(mark)}-{timestamp}.md")
    else:
        out_dir = os.path.dirname(output_path)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report_md)

    total_results = sum(len(o.results) for o in outcomes)
    checked = sum(1 for o in outcomes if o.checked_programmatically)
    manual = sum(1 for o in outcomes if not o.checked_programmatically)
    print(f"Report written to {output_path}")
    print(f"{total_results} candidate result(s) found across {checked} programmatic source(s); "
          f"{manual} source(s) require a manual search (see report).")

    return 0


def main() -> None:
    sys.exit(run())


if __name__ == "__main__":
    main()
