from __future__ import annotations

import logging
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from homepage2paper.config import Config
from homepage2paper.downloader.dedup import FileHashDeduper, UrlDeduper
from homepage2paper.downloader.pdf_downloader import PdfDownloader, get_domain
from homepage2paper.fetcher.html_fetcher import HtmlFetcher
from homepage2paper.fetcher.http_client import HttpClient
from homepage2paper.models import DownloadResult, NoResultError, PaperCandidate, classify_error
from homepage2paper.parser.homepage_parser import parse_homepage
from homepage2paper.parser.publication_extractor import extract_publications
from homepage2paper.resolver.pdf_detector import looks_like_pdf_url, validate_pdf_url
from homepage2paper.resolver.search_provider import (
    BingSearchProvider,
    NoopSearchProvider,
    OpenAlexProvider,
    SearchProvider,
)
from homepage2paper.resolver.search_resolver import SearchResolver
from homepage2paper.storage.cache import JsonCache
from homepage2paper.storage.manifest_writer import write_manifests
from homepage2paper.utils.url_tools import canonicalize_url

logger = logging.getLogger(__name__)


def run_pipeline(
    url: str,
    out_dir: str,
    config: Config,
    http_client: HttpClient | None = None,
    search_provider: SearchProvider | None = None,
) -> list[DownloadResult]:
    output = Path(out_dir)
    client = http_client or HttpClient(config)
    html_fetcher = HtmlFetcher(client)
    normalized_url, html = html_fetcher.fetch(url)
    soup = parse_homepage(html)
    papers = extract_publications(soup, normalized_url)
    domain = get_domain(normalized_url)
    url_deduper = UrlDeduper()
    hash_deduper = FileHashDeduper()
    downloader = PdfDownloader(client, config, hash_deduper)
    cache = JsonCache(output / ".cache" / "search")

    provider = search_provider
    if provider is None:
        if config.search_api_key:
            provider = BingSearchProvider(client, config.search_api_key)
        else:
            provider = OpenAlexProvider()
    resolver = SearchResolver(provider, client, config)

    def _handle_paper(paper: PaperCandidate) -> DownloadResult:
        trace_id = uuid.uuid4().hex[:8]
        paper.trace_id = trace_id
        logger.info("[%s] extract -> %s", trace_id, paper.title_guess)
        try:
            direct_pdf = _resolve_direct_pdf(client, paper, url_deduper)
            resolution_method = "direct_homepage"
            if not direct_pdf:
                resolution_method = "search_fallback"
                cache_key = canonicalize_url(paper.source_link) + "|" + paper.title_guess
                cached = cache.get(cache_key)
                if cached and cached.get("pdf_url"):
                    direct_pdf = cached["pdf_url"]
                else:
                    direct_pdf = resolver.resolve(paper)
                    cache.set(cache_key, {"pdf_url": direct_pdf})
            if not direct_pdf:
                raise NoResultError("missing PDF candidate")
            out_path, digest = downloader.download(
                direct_pdf,
                output,
                domain=domain,
                title=paper.title_guess,
                authors_guess=paper.authors_guess,
                year_guess=paper.year_guess,
                trace_id=trace_id,
            )
            return DownloadResult(
                title=paper.title_guess,
                source_link=paper.source_link,
                resolution_method=resolution_method,
                status="success",
                output_path=str(out_path),
                file_sha256=digest,
                trace_id=trace_id,
            )
        except Exception as exc:  # broad by design for pipeline robustness
            error_type, reason = classify_error(exc)
            return DownloadResult(
                title=paper.title_guess,
                source_link=paper.source_link,
                resolution_method="failed",
                status="failed",
                failure_reason=reason,
                error_type=error_type,
                trace_id=trace_id,
            )

    has_direct_pdf = any(
        any(looks_like_pdf_url(u) for u in p.out_links) for p in papers
    )
    workers = max(1, config.concurrency) if has_direct_pdf else 1

    results: list[DownloadResult] = []
    logger.info("processing %d papers (workers=%d)", len(papers), workers)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(_handle_paper, p) for p in papers]
        for future in as_completed(futures):
            results.append(future.result())
    write_manifests(output, results)
    return results


def _resolve_direct_pdf(client: HttpClient, paper: PaperCandidate, url_deduper: UrlDeduper) -> str:
    for url in paper.out_links:
        if url_deduper.seen(url):
            continue
        if not looks_like_pdf_url(url):
            continue
        if validate_pdf_url(client, url):
            return url
    return ""
