from homepage2paper.parser.title_cleaner import build_query, clean_title


def test_clean_title_removes_noise_and_year():
    raw = "Awesome Paper Title PDF slides 2024"
    assert clean_title(raw) == "Awesome Paper Title"


def test_build_query_wraps_title_quotes():
    query = build_query("Paper Name", "Alice Bob, Carol", "2022")
    assert query.startswith("\"Paper Name\"")
    assert "Alice Bob" in query
    assert "2022" in query
