from __future__ import annotations

import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from homepage2paper.config import Config
from homepage2paper.fetcher.http_client import HttpClient
from homepage2paper.pipeline import run_pipeline
from homepage2paper.resolver.search_provider import SearchProvider, SearchResult


class MockProvider(SearchProvider):
    def __init__(self, url: str):
        self.url = url

    def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        return [SearchResult(title="hit", url=self.url)]


def _start_server(root: Path):
    handler = partial(SimpleHTTPRequestHandler, directory=str(root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def test_html_fixture_extraction_and_search_fallback(tmp_path: Path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text(
        """
        <html><body>
          <ul>
            <li><strong>Direct Paper</strong> <a href="/files/direct.pdf">PDF</a> 2024</li>
            <li><strong>Fallback Paper</strong> <a href="/paper2.html">project page</a> 2023</li>
          </ul>
        </body></html>
        """,
        encoding="utf-8",
    )
    (site / "paper2.html").write_text("<html><body>paper page</body></html>", encoding="utf-8")
    (site / "search_hit.html").write_text(
        '<html><body><a href="/files/fallback.pdf">download pdf</a></body></html>',
        encoding="utf-8",
    )
    files_dir = site / "files"
    files_dir.mkdir()
    payload = b"%PDF-1.7\n" + (b"x" * 100)
    (files_dir / "direct.pdf").write_bytes(payload)
    (files_dir / "fallback.pdf").write_bytes(payload + b"2")

    server = _start_server(site)
    port = server.server_address[1]
    try:
        cfg = Config(timeout=5, concurrency=2, min_pdf_bytes=16)
        client = HttpClient(cfg)
        provider = MockProvider(f"http://127.0.0.1:{port}/search_hit.html")
        out = tmp_path / "out"
        results = run_pipeline(
            f"http://127.0.0.1:{port}/index.html",
            str(out),
            cfg,
            http_client=client,
            search_provider=provider,
        )
        assert len(results) == 2
        assert {r.status for r in results} == {"success"}
        methods = {r.resolution_method for r in results}
        assert "direct_homepage" in methods
        assert "search_fallback" in methods
        data = json.loads((out / "results.json").read_text(encoding="utf-8"))
        assert len(data) == 2
    finally:
        server.shutdown()
