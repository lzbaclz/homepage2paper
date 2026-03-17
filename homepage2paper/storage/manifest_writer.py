"""Write results.json and failed.json."""

import json
from pathlib import Path
from typing import Any

from homepage2paper.models import DownloadResult, ResolutionMethod


def result_to_dict(r: DownloadResult) -> dict[str, Any]:
    """Convert DownloadResult to JSON-serializable dict."""
    d: dict[str, Any] = {
        "title": r.title,
        "source_url": r.source_url,
        "resolution_method": r.resolution_method.value,
        "status": r.status,
    }
    if r.pdf_path:
        d["pdf_path"] = str(r.pdf_path)
    if r.failure_reason:
        d["failure_reason"] = r.failure_reason.value
    if r.failure_detail:
        d["failure_detail"] = r.failure_detail
    return d


def write_results(
    results: list[DownloadResult],
    out_dir: Path,
) -> None:
    """Write results.json and failed.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    all_dicts = [result_to_dict(r) for r in results]
    success = [r for r in results if r.status == "success"]
    failed = [r for r in results if r.status == "failed"]

    (out_dir / "results.json").write_text(
        json.dumps(all_dicts, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "failed.json").write_text(
        json.dumps([result_to_dict(r) for r in failed], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
