"""Content fixture verifies TF-IDF refit boundaries and sparse profiles."""

import numpy as np
from scipy.sparse import csr_matrix

from src.features.content import ContentEncoder, fitted_idf, user_profiles


def test_frozen_encoder_alignment_with_missing_metadata():
    spec = {"text_fields": ["title"], "categorical_fields": ["artist", "tags"],
            "ngram_range": [1, 2], "buckets": 65536}
    records = [
        {"title": "shared song", "artist": "A", "tags": ["genre 1"]},
        {"title": "shared song", "artist": "B"},
        {"title": None, "artist": None, "tags": []},
    ]
    encoder = ContentEncoder(spec, np.zeros(spec["buckets"], dtype=np.float32))
    counts = encoder.counts(records)
    df = np.bincount(counts.indices, minlength=spec["buckets"])
    encoding = ContentEncoder(spec, fitted_idf(df, len(records), 2, 1))
    vectors = encoding.transform(records)
    assert vectors.shape == (3, spec["buckets"])
    assert vectors.getnnz(axis=1).tolist()[2] == 0
    np.testing.assert_allclose((vectors[0] - vectors[1]).data, [])
    before = encoding.idf.copy()
    encoding.transform([{"title": "unseen holdout words"}])
    np.testing.assert_array_equal(encoding.idf, before)
    profiles = user_profiles(csr_matrix([[1, 0, 1], [0, 0, 0]]), vectors)
    assert profiles[1].nnz == 0
    np.testing.assert_allclose((profiles[0] - vectors[0]).data, 0, atol=1e-6)
