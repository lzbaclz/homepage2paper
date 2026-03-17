"""Main pipeline: fetch -> extract -> resolve PDF -> download -> output."""

import logging
from pathlib import Path
from urllib.parse import urlparse

import requests

from homepage2paper.config import Config
from homepage2paper.models import (
    DownloadResult,
    FailureReason,
    PaperCandidate,
    PdfCandidate,
    ResolutionMethod,
)
from homepage2paper.fetcher.html_fetcher import fetch_html_with_session
from homepage2paper.parser.homepage_parser import parse_homepage
from homepage2paper.parser.multi_page_parser import parse_homepage_with_subpages
from homepage2paper.parser.title_cleaner import clean_title
from homepage2paper.resolver.pdf_detector import (
    extract_pdf_candidates_from_links,
    is_likely_pdf_url,
    verify_pdf_url,
)
from homepage2paper.resolver.search_provider import BingSearchProvider, SearchProvider
from homepage2paper.resolver.search_resolver import resolve_via_search
from homepage2paper.downloader.pdf_downloader import download_pdf
from homepage2paper.downloader.dedup import dedup_by_url, file_sha256
from homepage2paper.storage.manifest_writer import write_results
from homepage2paper.fetcher.http_client import create_session
from homepage2paper.utils.logging import get_trace_id, log_paper_start

logger = logging.getLogger("homepage2paper")


def _dedup_file(path: Path, seen_hashes: dict[str, str]) -> Path:
    """Dedup by file hash: if duplicate, remove new file and return existing path."""
    try:
        h = file_sha256(path)
        if h in seen_hashes:
            path.unlink(missing_ok=True)
            return Path(seen_hashes[h])
        seen_hashes[h] = str(path)
        return path
    except Exception:
        return path


def run_pipeline(url: str, out_dir: Path, config: Config) -> list[DownloadResult]:
    """Run full pipeline for one URL."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    out_dir = Path(out_dir)
    # Organize by domain: downloads/{domain}/{year}/
    domain = urlparse(url).netloc or "unknown"
    download_base = out_dir / domain
    results_dir = out_dir  # results.json at root of out_dir

    results: list[DownloadResult] = []
    session = create_session(timeout=config.timeout, max_retries=config.max_retries)

    try:
        if config.follow_sub_pages:
            fetch_fn = lambda u, t: fetch_html_with_session(u, session, t)
            candidates = parse_homepage_with_subpages(
                url,
                fetch_fn,
                max_pages=config.max_sub_pages,
                max_depth=config.max_crawl_depth,
                timeout=config.timeout,
            )
        else:
            html, candidates = parse_homepage(url, timeout=config.timeout)
    except requests.exceptions.Timeout as e:
        logger.error("Timeout fetching homepage: %s", e)
        results.append(
            DownloadResult(
                title="(fetch failed)",
                source_url=url,
                resolution_method=ResolutionMethod.FAILED,
                status="failed",
                failure_reason=FailureReason.TIMEOUT,
                failure_detail=str(e),
            )
        )
        write_results(results, results_dir)
        return results
    except requests.exceptions.HTTPError as e:
        reason = FailureReason.FORBIDDEN if (e.response and e.response.status_code == 403) else FailureReason.NETWORK
        logger.error("HTTP error fetching homepage: %s", e)
        results.append(
            DownloadResult(
                title="(fetch failed)",
                source_url=url,
                resolution_method=ResolutionMethod.FAILED,
                status="failed",
                failure_reason=reason,
                failure_detail=str(e),
            )
        )
        write_results(results, results_dir)
        return results
    except requests.exceptions.RequestException as e:
        logger.error("Network error fetching homepage: %s", e)
        results.append(
            DownloadResult(
                title="(fetch failed)",
                source_url=url,
                resolution_method=ResolutionMethod.FAILED,
                status="failed",
                failure_reason=FailureReason.NETWORK,
                failure_detail=str(e),
            )
        )
        write_results(results, results_dir)
        return results
    except Exception as e:
        logger.error("Parse/fetch error: %s", e)
        results.append(
            DownloadResult(
                title="(fetch failed)",
                source_url=url,
                resolution_method=ResolutionMethod.FAILED,
                status="failed",
                failure_reason=FailureReason.PARSE,
                failure_detail=str(e),
            )
        )
        write_results(results, results_dir)
        return results

    logger.info("Extracted %d paper candidates from %s", len(candidates), url)

    seen_pdf_urls: set[str] = set()
    seen_file_hashes: dict[str, str] = {}  # hash -> path

    for paper in candidates:
        trace_id = get_trace_id()
        log_paper_start(trace_id, paper.title_guess, "extract")

        # Stage C: Direct PDF from links
        pdf_candidates = extract_pdf_candidates_from_links(
            paper.out_links_with_anchors, paper.source_url
        )

        # Also check .pdf URLs that might not have been caught by anchor
        for u in paper.out_links:
            if is_likely_pdf_url(u) and not any(p.url == u for p in pdf_candidates):
                pdf_candidates.append(PdfCandidate(url=u, source="direct_homepage", title=paper.title_guess))

        pdf_path = None
        resolution = ResolutionMethod.FAILED
        failure_reason = FailureReason.NO_RESULT
        failure_detail = "No PDF link found on homepage"

        for pc in pdf_candidates:
            if not dedup_by_url(seen_pdf_urls, pc.url):
                continue
            if verify_pdf_url(pc.url, session, timeout=config.timeout):
                year_dir = download_base / (paper.year_guess or "unknown")
                pdf_path = download_pdf(
                    pc.url,
                    year_dir,
                    paper,
                    session,
                    timeout=config.timeout * 2,
                    min_size=config.min_pdf_size,
                )
                if pdf_path:
                    pdf_path = _dedup_file(pdf_path, seen_file_hashes)
                    resolution = ResolutionMethod.DIRECT_HOMEPAGE
                    failure_reason = None
                    failure_detail = None
                    break

        # P1: Search fallback when no direct PDF (only when API key is set)
        if not pdf_path and clean_title(paper.title_guess) and config.search_api_key:
            search_provider: SearchProvider = BingSearchProvider(
                config.search_api_key, timeout=config.timeout
            )
            search_candidates = resolve_via_search(
                paper, search_provider, session, timeout=config.timeout
            )
            for pc in search_candidates:
                if not dedup_by_url(seen_pdf_urls, pc.url):
                    continue
                year_dir = download_base / (paper.year_guess or "unknown")
                pdf_path = download_pdf(
                    pc.url,
                    year_dir,
                    paper,
                    session,
                    timeout=config.timeout * 2,
                    min_size=config.min_pdf_size,
                )
                if pdf_path:
                    pdf_path = _dedup_file(pdf_path, seen_file_hashes)
                    resolution = ResolutionMethod.SEARCH_FALLBACK
                    failure_reason = None
                    failure_detail = None
                    break

        if pdf_path:
            results.append(
                DownloadResult(
                    title=paper.title_guess,
                    source_url=paper.source_url,
                    resolution_method=resolution,
                    status="success",
                    pdf_path=str(pdf_path),
                )
            )
            logger.info("[%s] Downloaded: %s", trace_id, pdf_path.name)
        else:
            # P0: no search fallback yet, record as failed
            results.append(
                DownloadResult(
                    title=paper.title_guess,
                    source_url=paper.source_url,
                    resolution_method=ResolutionMethod.FAILED,
                    status="failed",
                    failure_reason=failure_reason,
                    failure_detail=failure_detail,
                )
            )
            logger.info("[%s] Failed: %s", trace_id, failure_detail)

    write_results(results, results_dir)
    logger.info("Wrote results to %s", results_dir)
    return results
