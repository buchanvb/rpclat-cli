"""Command line entry point for the JSON-RPC latency probe."""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from probe import annotate_freshness, parse_endpoints, sample
from report import render_table, store, to_json


def build_parser():
    """Build the argument parser used by the CLI and by tests."""
    parser = argparse.ArgumentParser(
        prog="rpclat",
        description="Measure JSON-RPC latency and block freshness across endpoints.",
    )
    parser.add_argument("endpoints", type=Path, help="file with one endpoint per line")
    parser.add_argument("--samples", type=int, default=5, help="calls per endpoint")
    parser.add_argument(
        "--timeout", type=float, default=5.0, help="per-call timeout in seconds"
    )
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    parser.add_argument("--db", type=Path, help="sqlite file used to append each run")
    return parser


def run(args, transport=None):
    """Probe every endpoint listed in args.endpoints and annotate freshness."""
    if args.samples < 1:
        raise SystemExit("--samples must be at least 1")
    endpoints = parse_endpoints(args.endpoints.read_text(encoding="utf-8"))
    options = {"samples": args.samples, "timeout": args.timeout}
    if transport is not None:
        options["transport"] = transport
    rows = [sample(endpoint, **options) for endpoint in endpoints]
    annotate_freshness(rows)
    run_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    if args.db is not None:
        store(rows, run_at, args.db)
    return rows, run_at


def main(argv=None, transport=None):
    """Parse arguments, run the probe, and print the report."""
    args = build_parser().parse_args(argv)
    rows, run_at = run(args, transport=transport)
    if args.json:
        print(to_json(rows, run_at))
    else:
        print(render_table(rows))
    return 0 if all(row["samples"] for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
