from homepage2paper.downloader.file_namer import make_filename


def test_make_filename_expected_shape():
    name = make_filename("A Great Paper", "John Doe, Jane", "2021")
    assert "Doe" in name
    assert "2021" in name
    assert "Great" in name or "great" in name
    assert name.endswith(".pdf")
