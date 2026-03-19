"""Tests for dedup module."""

from pathlib import Path

from homepage2paper.downloader.dedup import FileHashDeduper, UrlDeduper
from homepage2paper.utils.url_tools import canonicalize_url


def test_canonicalize_url_strips_fragment():
    assert "#section" not in canonicalize_url("https://example.com/page#section")
    assert canonicalize_url("https://example.com/page#section") == "https://example.com/page"


def test_canonicalize_url_strips_utm():
    u = "https://example.com/page?utm_source=foo&id=1"
    assert "utm_source" not in canonicalize_url(u)
    assert "id=1" in canonicalize_url(u)


def test_url_deduper():
    d = UrlDeduper()
    assert d.seen("https://example.com/a.pdf") is False
    assert d.seen("https://example.com/a.pdf") is True
    assert d.seen("https://example.com/a.pdf?utm_source=x") is True


def test_file_hash_sha256(tmp_path: Path):
    f = tmp_path / "test.txt"
    f.write_text("hello")
    h = FileHashDeduper.sha256(f)
    assert len(h) == 64
    assert h == FileHashDeduper.sha256(f)


def test_file_hash_deduper(tmp_path: Path):
    f1 = tmp_path / "a.txt"
    f2 = tmp_path / "b.txt"
    f1.write_text("same")
    f2.write_text("same")
    d = FileHashDeduper()
    h1 = d.sha256(f1)
    h2 = d.sha256(f2)
    assert d.seen_hash(h1) is False
    assert d.seen_hash(h2) is True
