import hashlib

import pytest

from ai_app.lesson23_chunking import split_document


def make_document(text, page_number=2):
    return {
        "document_id": "sample-document",
        "source": "sample.pdf",
        "file_type": "pdf",
        "page_number": page_number,
        "text": text,
        "content_hash": hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()
    }


def test_overlap_and_positions():
    document = make_document("ABCDEFGHIJ")

    chunks = split_document(
        document,
        chunk_size=6,
        overlap=2
    )

    assert len(chunks) == 2
    assert chunks[0]["text"] == "ABCDEF"
    assert chunks[1]["text"] == "EFGHIJ"

    assert chunks[0]["start_char"] == 0
    assert chunks[0]["end_char"] == 6
    assert chunks[1]["start_char"] == 4
    assert chunks[1]["end_char"] == 10

    assert chunks[0]["source"] == "sample.pdf"
    assert chunks[0]["page_number"] == 2


def test_invalid_overlap():
    with pytest.raises(ValueError, match="overlap"):
        split_document(
            make_document("ABCDEFGHIJ"),
            chunk_size=6,
            overlap=6
        )


def test_different_pages_have_distinct_chunk_ids():
    first_page = split_document(
        make_document("相同正文", page_number=1)
    )
    second_page = split_document(
        make_document("相同正文", page_number=2)
    )

    assert len(first_page) == 1
    assert len(second_page) == 1

    assert (
        first_page[0]["chunk_id"]
        != second_page[0]["chunk_id"]
    )