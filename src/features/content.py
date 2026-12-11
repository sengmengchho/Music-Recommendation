"""Bounded sparse text and categorical encodings from the training catalog (P04.5)."""

from dataclasses import dataclass
from itertools import chain
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from time import monotonic

import numpy as np
import pyarrow.parquet as pq
from scipy import sparse
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.preprocessing import normalize

from src.config import CONFIG_DIR
from src.features.bundle import load_stage, write_stage
from src.preprocessing.clean import sha256
from src.preprocessing.contract import atomic_run, write_json


WORDS = re.compile(r"(?u)\b\w[\w'-]*\b")
CATEGORIES = ("artist", "album", "genre", "tags")


@dataclass(frozen=True)
class FieldAnalyzer:
    text_fields: tuple[str, ...]
    ngram_range: tuple[int, int]
    categorical_fields: tuple[str, ...]

    def __call__(self, record):
        for field in self.text_fields:
            value = record.get(field)
            if value:
                terms = WORDS.findall(value.casefold())
                for length in range(self.ngram_range[0], self.ngram_range[1] + 1):
                    for offset in range(len(terms) - length + 1):
                        yield f"text:{field}:" + " ".join(terms[offset:offset + length])
        for field in self.categorical_fields:
            value = record.get(field)
            choices = value if isinstance(value, list) else [value]
            for label in choices:
                if label and label.strip():
                    yield f"category:{field}:" + " ".join(label.casefold().split())


@dataclass(frozen=True)
class ContentEncoder:
    spec: dict
    idf: np.ndarray

    def counts(self, records):
        return HashingVectorizer(
            analyzer=FieldAnalyzer(
                tuple(self.spec["text_fields"]), tuple(self.spec["ngram_range"]), tuple(self.spec["categorical_fields"]),
            ),
            n_features=self.spec["buckets"], alternate_sign=False, norm=None, dtype=np.float32,
        ).transform(records)

    def transform(self, records):
        return self.weight(self.counts(records))

    def weight(self, counts):
        counts.data *= self.idf[counts.indices]
        counts.eliminate_zeros()
        return normalize(counts, norm="l2", copy=False)

    @classmethod
    def load(cls, directory):
        from src.preprocessing.finalize import read_json

        spec = read_json(directory / "encoder.json")
        weights = np.load(directory / "idf.npy", allow_pickle=False)
        if weights.shape != (spec["buckets"],) or not np.isfinite(weights).all() or np.any(weights < 0):
            raise ValueError("Invalid stored encoder")
        return cls(spec, weights)


def fitted_idf(counts, documents, min_df, max_df):
    if documents < 1 or np.any((counts < 0) | (counts > documents)):
        raise ValueError("Invalid training document frequencies")
    weights = (np.log((1 + documents) / (1 + counts)) + 1).astype(np.float32)
    weights[(counts < min_df) | (counts > documents * max_df)] = 0
    return weights


def user_profiles(training_histories, item_vectors):
    if not sparse.issparse(training_histories) or not sparse.issparse(item_vectors):
        raise ValueError("Profiles require sparse input")
    return normalize((training_histories @ item_vectors).tocsr(), norm="l2", copy=False)


def build_content(frozen, root, manifest, validation, batch_size, models):
    start = monotonic()
    digest = manifest["files"]["train.parquet"]["sha256"]
    catalog = load_stage(root, "catalog", digest)
    cfg = models["content"]
    if cfg["vectorizer"] != "tfidf":
        raise ValueError("Feature pipeline expects the configured TF-IDF policy")
    spec = {
        "algorithm": "field_namespaced_hashing_tfidf",
        "fit_split": "train",
        "buckets": cfg["max_features"], "min_df": cfg["min_df"], "max_df": cfg["max_df"],
        "ngram_range": cfg["ngram_range"], "text_fields": cfg["text_fields"],
        "categorical_fields": list(CATEGORIES),
    }
    fields = list(dict.fromkeys(chain(spec["text_fields"], CATEGORIES)))
    df = np.zeros(spec["buckets"], dtype=np.int64)
    encoder = ContentEncoder(spec, np.zeros(spec["buckets"], dtype=np.float32))
    offset = 0
    with atomic_run(root / "content") as output:
        with TemporaryDirectory(dir=output) as temp:
            temporary = Path(temp)
            parts = []
            with pq.ParquetFile(root / "catalog" / "items.parquet") as source:
                for batch in source.iter_batches(batch_size=min(batch_size, 8192), columns=["item_index", *fields]):
                    expected = np.arange(offset, offset + batch.num_rows)
                    if not np.array_equal(batch.column("item_index").to_numpy(), expected):
                        raise ValueError("Content input catalog is not in frozen item order")
                    counts = encoder.counts(batch.select(fields).to_pylist())
                    df += np.bincount(counts.indices, minlength=len(df))
                    shard = temporary / f"{len(parts):05d}.npz"
                    sparse.save_npz(shard, counts, compressed=False)
                    parts.append(shard)
                    offset += batch.num_rows
            if offset != catalog["items"]:
                raise ValueError("Content document count does not match the training catalog")
            idf = fitted_idf(df, offset, spec["min_df"], spec["max_df"])
            encoder = ContentEncoder(spec, idf)
            matrix = sparse.vstack([encoder.weight(sparse.load_npz(part)) for part in parts], format="csr")
        matrix.sort_indices()
        if matrix.shape != (offset, spec["buckets"]) or not np.isfinite(matrix.data).all():
            raise ValueError("Content matrix dimensions or weights are invalid")
        sparse.save_npz(output / "item_features.npz", matrix)
        np.save(output / "idf.npy", idf, allow_pickle=False)
        write_json(output / "encoder.json", spec)
        return write_stage(output, {
            "frozen_train_sha256": digest, "fit_split": "train", "models_config_sha256": sha256(CONFIG_DIR / "models.yaml"),
            "shape": list(matrix.shape), "nnz": matrix.nnz, "active_buckets": int(np.count_nonzero(idf)),
            "nonempty_rows": int(np.count_nonzero(np.diff(matrix.indptr))),
            "csr_bytes": sum(value.nbytes for value in (matrix.data, matrix.indices, matrix.indptr)),
            "encoder": spec["algorithm"],
        }, start)
