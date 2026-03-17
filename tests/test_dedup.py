"""Tests for dedup module."""

from pathlib import Path

import pytest

from homepage2paper.downloader.dedup import (
    canonical_url,
    dedup_by_hash,
    dedup_by_url,
    file_sha256,
)


def test_canonical_url_strips_fragment():
    assert "#section" not in canonical_url("https://example.com/page#section")
    assert canonical_url("https://example.com/page#section") == "https://example.com/page"


def test_canonical_url_strips_utm():
    u = "https://example.com/page?utm_source=foo&id=1"
    assert "utm_source" not in canonical_url(u)
    assert "id=1" in canonical_url(u)


def test_dedup_by_url():
    seen: set[str] = set()
    assert dedup_by_url(seen, "https://example.com/a.pdf") is True
    assert dedup_by_url(seen, "https://example.com/a.pdf") is False
    assert dedup_by_url(seen, "https://example.com/a.pdf?utm=x") is False  # same canonical


def test_file_sha256(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("hello")
    h = file_sha256(f)
    assert len(h) == 64
    assert h == file_sha256(f)


def test_dedup_by_hash(tmp_path):
    f1 = tmp_path / "a.txt"
    f2 = tmp_path / "b.txt"
    f1.write_text("same")
    f2.write_text("same")
    seen: set[str] = set()
    assert dedup_by_hash(seen, f1) is True
    assert dedup_by_hash(seen, f2) is False
