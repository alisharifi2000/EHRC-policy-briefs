"""One-command CLI runner for the general literature -> policy brief -> dashboard pipeline."""

from __future__ import annotations

import argparse
from src.config import ensure_directories


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="General DOI-to-Policy-Brief pipeline: discover -> extract full text -> synthesize Excel/JSON -> build interactive dashboard."
    )
    parser.add_argument(
        "--steps",
        default="1,2,3,4",
        help="Comma-separated steps to run (default: 1,2,3,4).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-fetch and overwrite cached API metadata / extracted files.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Max concurrent worker threads for Steps 1 and 2 (default: 4).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ensure_directories()
    steps = {int(s.strip()) for s in args.steps.split(",") if s.strip().isdigit()}

    if 1 in steps:
        from src.step1_discover import run_step1
        run_step1(force=args.force, max_workers=args.workers)
    if 2 in steps:
        from src.step2_extract import run_step2
        run_step2(force=args.force, max_workers=args.workers)
    if 3 in steps:
        from src.step3_synthesize import run_step3
        run_step3()
    if 4 in steps:
        from src.step4_build_dashboard import run_step4
        run_step4()


if __name__ == "__main__":
    main()
