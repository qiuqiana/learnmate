import numpy as np
import pytest

from ai_app.lesson24_embed_chunks import validate_embeddings


def test_reject_row_count_mismatch():
    chunks = [
        {"chunk_id": "a"},
        {"chunk_id": "b"}
    ]
    vectors = np.array([[1.0, 0.0]], dtype=np.float32)

    with pytest.raises(ValueError, match="数量"):
        validate_embeddings(chunks, vectors)


def test_reject_duplicate_chunk_ids():
    chunks = [
        {"chunk_id": "a"},
        {"chunk_id": "a"}
    ]
    vectors = np.array(
        [[1.0, 0.0], [0.0, 1.0]],
        dtype=np.float32
    )

    with pytest.raises(ValueError, match="重复"):
        validate_embeddings(chunks, vectors)


def test_reject_invalid_numbers():
    chunks = [{"chunk_id": "a"}]
    vectors = np.array([[np.nan, 0.0]], dtype=np.float32)

    with pytest.raises(ValueError, match="NaN"):
        validate_embeddings(chunks, vectors)