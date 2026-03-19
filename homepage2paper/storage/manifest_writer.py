from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path

from homepage2paper.models import DownloadResult


def write_manifests(out_dir: Path, results: list[DownloadResult]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    result_dicts = [asdict(r) for r in results]
    failed = [r for r in result_dicts if r["status"] != "success"]
    (out_dir / "results.json").write_text(
        json.dumps(result_dicts, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "failed.json").write_text(
        json.dumps(failed, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with (out_dir / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["title", "source_link", "resolution_method", "status", "output_path", "failure_reason"],
        )
        writer.writeheader()
        for row in result_dicts:
            writer.writerow(
                {
                    "title": row["title"],
                    "source_link": row["source_link"],
                    "resolution_method": row["resolution_method"],
                    "status": row["status"],
                    "output_path": row["output_path"],
                    "failure_reason": row["failure_reason"],
                }
            )
