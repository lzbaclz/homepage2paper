from homepage2paper.resolver.pdf_detector import is_pdf_response, looks_like_pdf_url


def test_looks_like_pdf_url_by_suffix():
    assert looks_like_pdf_url("https://a.org/paper.pdf")


def test_looks_like_pdf_url_by_anchor_text():
    assert looks_like_pdf_url("https://a.org/view?id=1", "Download PDF")


def test_is_pdf_response_by_header():
    assert is_pdf_response("application/pdf", b"not-pdf")


def test_is_pdf_response_by_magic_bytes():
    assert is_pdf_response("text/plain", b"%PDF-1.4")
