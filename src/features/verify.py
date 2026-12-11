"""Reload and verify the actual Phase 04 feature bundle (P04.7)."""

from datetime import datetime
from time import monotonic

import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq
from scipy import sparse

from src.config import CONFIG_DIR, PROJECT_ROOT
from src.features.bundle import load_stage, write_stage
from src.features.catalog import FIELDS, SCHEMA
from src.features.content import ContentEncoder, user_profiles
from src.features.evaluation import assert_support, query_index
from src.features.mappings import load_mappings
from src.preprocessing.clean import sha256
from src.preprocessing.contract import atomic_run
from scripts.compare_preprocessing import _publish


STAGES = ("mappings", "interactions", "weights", "catalog", "content", "evaluation")


def check_same_pattern(reference, transformed):
    transformed.check_format(full_check=True)
    if (reference.shape != transformed.shape or not transformed.has_canonical_format
            or not np.array_equal(reference.indptr, transformed.indptr)
            or not np.array_equal(reference.indices, transformed.indices)):
        raise ValueError("Sparse transformed weights changed the interaction pattern")


def _check_catalog(path, maps, stats, limit, expected_sources, content, encoder, batch_size):
    offset = sampled = 0
    observed = dict.fromkeys(FIELDS, 0)
    with pq.ParquetFile(path) as f:
        if not f.schema_arrow.equals(SCHEMA):
            raise ValueError("Catalog schema differs from the versioned contract")
        for batch in f.iter_batches(batch_size=batch_size):
            end = offset + batch.num_rows
            if (not np.array_equal(batch.column("item_index").to_numpy(), np.arange(offset, end))
                    or not np.array_equal(
                        np.asarray(batch.column("recording_key").to_pylist(), dtype="S"), maps.items[offset:end],
                    )):
                raise ValueError("Catalog is not aligned with train item indexes")
            for name in FIELDS:
                provenance = batch.column(f"{name}_provenance")
                times = pc.struct_field(provenance, "timestamp")
                source_files = pc.struct_field(provenance, "source_file")
                source_rows = pc.struct_field(provenance, "source_row")
                latest = pc.max(times).as_py()
                if (not pc.is_valid(provenance).equals(pc.is_valid(batch.column(name)))
                        or (latest is not None and latest >= limit)):
                    raise ValueError("Catalog provenance is missing or outside training time")
                for source in pc.unique(source_files).to_pylist():
                    if source is None:
                        continue
                    span = pc.filter(source_rows, pc.fill_null(pc.equal(source_files, source), False))
                    if (source not in expected_sources or pc.min(span).as_py() < 0
                            or pc.max(span).as_py() >= expected_sources[source]["rows"]):
                        raise ValueError("Catalog provenance lineage is invalid")
                observed[name] += len(times) - times.null_count
            sample = batch.select(FIELDS).slice(0, min(8, batch.num_rows)).to_pylist()
            actual = encoder.transform(sample)
            delta = actual - content[offset:offset + len(sample)]
            if delta.nnz and not np.allclose(delta.data, 0, atol=1e-6):
                raise ValueError("Reapplied content encoder disagrees with persisted rows")
            sampled += len(sample)
            offset = end
    if offset != len(maps.items) or observed != stats["nonempty_items_by_field"]:
        raise ValueError("Catalog metadata coverage disagrees with its manifest")
    return sampled


def _validate_eval(root, validation, counts, evaluation):
    cohorts = {}
    for split in ("validation", "test"):
        path = root / "evaluation"
        relevance = pq.read_table(path / f"{split}_relevance.parquet")
        query = pq.read_table(path / f"{split}_queries.parquet")
        if not query.equals(query_index(relevance, counts)):
            raise ValueError("Saved query spans or history pointers are inconsistent")
        actual = assert_support(relevance, validation["splits"][split])
        if any(value != evaluation["support"][split][scope] for scope, value in actual.items()):
            raise ValueError("Saved evaluation support differs from its manifest")
        all_users, all_items = relevance["user_id"], relevance["recording_key"]
        warm_user = relevance["listener_index"].to_numpy() >= 0
        warm_item = relevance["catalog_index"].to_numpy() >= 0
        burst = relevance["burst_events"].to_numpy()
        rest = relevance["outside_burst_events"].to_numpy()
        cohorts[split] = {}
        for scope, events in (("all", burst + rest), ("burst", burst), ("outside_burst", rest)):
            base = validation["splits"][split][scope]
            result = {}
            for label, values, warm in (("listeners", all_users, warm_user), ("items", all_items, warm_item)):
                for temperature, mask in (("warm", warm), ("cold", ~warm)):
                    key = f"{temperature}_{label}"
                    result[key] = len(pc.unique(pc.filter(values, (events > 0) & mask)))
                    if result[key] != base[key]:
                        raise ValueError("Warm/cold distinct counts disagree with Phase 03")
            result["interaction_cohorts"] = {
                f"{user_label}_listener_{item_label}_item": int(events[user_mask & item_mask].sum())
                for user_label, user_mask in (("warm", warm_user), ("cold", ~warm_user))
                for item_label, item_mask in (("warm", warm_item), ("cold", ~warm_item))
            }
            if result["interaction_cohorts"] != base["interaction_cohorts"]:
                raise ValueError("Warm/cold interaction counts disagree with Phase 03")
            cohorts[split][scope] = result
    return cohorts


def build_verification(frozen, root, manifest, validation, batch_size):
    import json

    start = monotonic()
    digest = manifest["files"]["train.parquet"]["sha256"]
    stages = {name: load_stage(root, name, digest) for name in STAGES}
    model_digest = sha256(CONFIG_DIR / "models.yaml")
    if (any(stages[name]["models_config_sha256"] != model_digest for name in ("content", "weights"))
            or stages["evaluation"]["evaluation_config_sha256"] != sha256(CONFIG_DIR / "evaluation.yaml")
            or stages["evaluation"]["test_scoring"] != "frozen"
            or stages["evaluation"]["holdout_sha256"] != {
                split: manifest["files"][f"{split}.parquet"]["sha256"] for split in ("validation", "test")
            }):
        raise ValueError("Feature, evaluation or upstream split fingerprints changed")
    maps = load_mappings(root, digest)
    counts = sparse.load_npz(root / "interactions" / "play_counts.npz")
    log = sparse.load_npz(root / "weights" / "log1p_play_counts.npz")
    confidence = sparse.load_npz(root / "weights" / "als_confidence.npz")
    counts.check_format(full_check=True)
    shape = (len(maps.users), len(maps.items))
    checks = (list(shape) == stages["interactions"]["shape"]
              and counts.shape == shape and counts.has_canonical_format
              and counts.nnz == validation["splits"]["train"]["pairs"]
              and counts.sum() == validation["splits"]["train"]["rows"])
    if not checks:
        raise ValueError("Reopened sparse play counts do not reconcile")
    check_same_pattern(counts, log)
    check_same_pattern(counts, confidence)
    if (not np.allclose(log.data, np.log1p(counts.data), rtol=1e-6)
            or not np.allclose(confidence.data, 1 + stages["weights"]["alpha_in_formula"] * log.data, rtol=1e-6)
            or stages["weights"]["implicit_estimator_alpha"] != 1):
        raise ValueError("Reopened interaction weights do not meet the confidence formula")

    content = sparse.load_npz(root / "content" / "item_features.npz")
    encoder = ContentEncoder.load(root / "content")
    content.check_format(full_check=True)
    if (content.shape != (shape[1], encoder.spec["buckets"]) or not content.has_canonical_format
            or not np.isfinite(content.data).all()
            or content.nnz != stages["content"]["nnz"]):
        raise ValueError("Reopened content CSR is invalid")
    cutoff = int(datetime.fromisoformat(manifest["cutoffs_utc"]["validation_start_utc"]).timestamp())
    sampled = _check_catalog(root / "catalog" / "items.parquet", maps, stages["catalog"], cutoff,
                             manifest["sources"], content, encoder, batch_size)
    profile_rows = min(4, shape[0])
    profile = user_profiles(log[:profile_rows], content)
    if profile.shape != (profile_rows, content.shape[1]) or not np.isfinite(profile.data).all():
        raise ValueError("Sparse user profiles did not align with frozen item vectors")
    cohorts = _validate_eval(root, validation, counts, stages["evaluation"])
    storage = {stage: sum((root / stage / name).stat().st_size for name in data["files"])
               for stage, data in stages.items()}
    with atomic_run(root / "verification") as output:
        stats = write_stage(output, {
            "frozen_train_sha256": digest,
            "phase03_manifest_sha256": sha256(frozen / "manifest.json"),
            "stage_manifests_sha256": {stage: sha256(root / stage / "manifest.json") for stage in STAGES},
            "verified": True, "test_scoring": "frozen", "content_rows_reproduced": sampled,
            "feature_bytes_by_stage": storage, "feature_bytes_total": sum(storage.values()),
            "cohorts": cohorts,
        }, start)
    report = {"verification": stats, "stages": stages}
    _publish(PROJECT_ROOT / "reports" / "phase04_feature_statistics.json",
             json.dumps(report, indent=2, sort_keys=True) + "\n")
    return {key: value for key, value in stats.items() if key != "cohorts"}
