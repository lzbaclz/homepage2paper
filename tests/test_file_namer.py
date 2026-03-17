"""Tests for file_namer."""

import pytest
from homepage2paper.downloader.file_namer import (
    slugify,
    first_author_surname,
    make_pdf_filename,
)


def test_slugify():
    assert slugify("Hello World") == "Hello_World"
    assert slugify("Attention Is All You Need!") == "Attention_Is_All_You_Need"
    assert slugify("Lluís Vilanova") == "Lluis_Vilanova"
    assert slugify("a" * 100)[:80] == "a" * 80


def test_first_author_surname():
    assert first_author_surname("John Doe") == "doe"
    assert first_author_surname("Jane Smith, Bob Lee") == "smith"
    assert first_author_surname("Jinlei Hu , Bo Chen") == "hu"
    assert first_author_surname("") == "unknown"


def test_make_pdf_filename():
    fn = make_pdf_filename("My Paper", "John Doe", "2024")
    assert fn.endswith(".pdf")
    assert "doe" in fn
    assert "2024" in fn
    assert fn.startswith("My_Paper__")
