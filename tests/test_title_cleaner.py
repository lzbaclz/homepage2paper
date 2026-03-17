"""Tests for title_cleaner."""

import pytest
from homepage2paper.parser.title_cleaner import clean_title


def test_clean_title_empty():
    assert clean_title("") == ""
    assert clean_title("   ") == ""


def test_clean_title_strips_pdf_suffix():
    assert clean_title("My Paper PDF") == "My Paper"
    assert clean_title("My Paper [PDF]") == "My Paper"


def test_clean_title_strips_year():
    assert clean_title("My Paper 2024") == "My Paper"
    assert clean_title("My Paper (2024)") == "My Paper"


def test_clean_title_strips_venue():
    assert "ACL" not in clean_title("My Paper (ACL 2024)")
    assert "EMNLP" not in clean_title("My Paper [EMNLP]")


def test_clean_title_preserves_core():
    assert "Attention" in clean_title("Attention Is All You Need (NeurIPS 2017)")
    assert "BERT" in clean_title("BERT: Pre-training [PDF]")
