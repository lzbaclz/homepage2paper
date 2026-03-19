from __future__ import annotations

import argparse
import json

from homepage2paper.config import Config
from homepage2paper.pipeline import run_pipeline
from homepage2paper.utils.logging import setup_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="homepage2paper")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--url", required=True)
    run.add_argument("--out", required=True)
    run.add_argument("--config", default=None)
    run.add_argument("--timeout", type=int, default=None)
    run.add_argument("--concurrency", type=int, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    setup_logging()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "run":
        cfg = Config.from_sources(args.config, args.timeout, args.concurrency)
        results = run_pipeline(args.url, args.out, cfg)
        ok = sum(1 for r in results if r.status == "success")
        print(json.dumps({"total": len(results), "success": ok, "failed": len(results) - ok}))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
