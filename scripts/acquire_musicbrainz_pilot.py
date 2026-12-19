"""One authorized, bounded MusicBrainz API run; persist only the permitted projection."""

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import UTC, datetime
from email.utils import format_datetime, parsedate_to_datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import resource
import signal
import ssl
import stat
import sys
from time import monotonic, sleep
from urllib.parse import urljoin, urlsplit

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import load_yaml
from src.preprocessing.clean import sha256
from src.preprocessing.contract import load_preprocessing_config
from src.preprocessing.finalize import read_json

HOST = "musicbrainz.org"
CONFIG = ROOT / "configs/musicbrainz_api_pilot.yaml"
LOCK = "f672b8822c0ea5446787cf91a798c879b33083925e9efe8e53e15d548c7e9472"
ITEMS = "ea6fc98737760c1edd9e93b6906bf22e577fa87556d9e120bd990378f7697058"
UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
SALT = "p06a2-mb-v1|"
FIELDS = ("recording_mbid", "title", "duration_ms", "ordered_artist_credits",
          "artist_mbid", "credited_name", "canonical_name")


class StopPilot(Exception):
    """Record a bounded stop reason without exposing request payloads."""


def utc_now():
    return datetime.now(UTC).isoformat()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def config():
    settings = load_yaml(CONFIG)
    if (settings["version"] != 1 or settings["run_id"] != "musicbrainz-api-v1"
            or settings["private_directory"] != "~/.local/share/music_recommendation/phase06a/p06a2/musicbrainz"
            or settings["per_stratum"] != 25 or not 100 <= settings["request_cap"] <= 120
            or not 1.0 <= settings["minimum_interval_seconds"] <= 5
            or not 1 <= settings["request_deadline_seconds"] <= 12
            or not 1024 <= settings["max_response_bytes"] <= 131072
            or settings["transport_retries"] not in (0, 1)):
        raise StopPilot("configuration exceeds the approved pilot scope")
    return settings


def select_keys(keys, popularity_order, per_stratum):
    if (len(popularity_order) != len(keys)
            or not np.issubdtype(popularity_order.dtype, np.integer)
            or not np.array_equal(np.sort(popularity_order), np.arange(len(keys)))):
        raise StopPilot("frozen popularity indices are not a catalog permutation")
    eligible = [(int(i), keys[i]) for i in popularity_order if re.fullmatch("mbid:" + UUID, keys[i])]
    if len({key for _, key in eligible}) != len(eligible):
        raise StopPilot("duplicate direct recording keys")
    def rank(item):
        return hashlib.sha256((SALT + item[1]).encode()).digest(), item[1]
    sample = []
    size = len(eligible)
    for stratum in range(4):
        rows = eligible[stratum * size // 4:(stratum + 1) * size // 4]
        if len(rows) < per_stratum:
            raise StopPilot("insufficient direct recording keys in a stratum")
        sample.extend((stratum + 1, key, index) for index, key in sorted(rows, key=rank)[:per_stratum])
    # Preserve the original stratum design but do not submit popularity order.
    return sorted(sample, key=lambda row: rank((row[2], row[1])))


def frozen_inputs(settings):
    lock_path = ROOT / "reports/phase06_evaluation_lock.json"
    if sha256(lock_path) != LOCK:
        raise StopPilot("Phase 06 lock mismatch")
    lock = read_json(lock_path)
    parent = Path(load_preprocessing_config()["private_directory"]).expanduser()
    feature_root = parent / "features-v1"
    manifest_path = feature_root / "manifest.json"
    if sha256(manifest_path) != lock["upstream_sha256"]["phase04_feature_manifest"]:
        raise StopPilot("Phase 04 manifest mismatch")
    manifest = read_json(manifest_path)
    paths = {
        "items": (feature_root / "mappings/items.parquet", ITEMS),
        "catalog": (feature_root / "catalog/items.parquet", manifest["files"]["catalog"]["items.parquet"]),
        "fallback": (parent / "models-v1/popularity/fallback_order.npy",
                     lock["standalone_payload_sha256"]["popularity"]["fallback_order.npy"]),
    }
    if manifest["fit_split"] != "train" or any(sha256(p) != digest for p, digest in paths.values()):
        raise StopPilot("frozen training inputs mismatch")
    keys = pq.read_table(paths["items"][0], columns=["recording_key"]).column(0).to_pylist()
    order = np.load(paths["fallback"][0], allow_pickle=False, mmap_mode="r")
    sample = select_keys(keys, order, settings["per_stratum"])
    if sample != select_keys(keys, order, settings["per_stratum"]):
        raise StopPilot("sample reproduction mismatch")
    wanted = {index: key for _, key, index in sample}
    baseline = {}
    catalog = pq.ParquetFile(paths["catalog"][0])
    for batch in catalog.iter_batches(columns=["item_index", "recording_key", "title", "artist"], batch_size=32768):
        indices = batch.column(0).to_pylist()
        for position, index in enumerate(indices):
            if index in wanted:
                key = batch.column(1)[position].as_py()
                if key != wanted[index]:
                    raise StopPilot("training catalog and item axis disagree")
                baseline[key[5:]] = {name: clean_text(batch.column(col)[position].as_py())
                                     for col, name in ((2, "title"), (3, "artist"))}
    if len(baseline) != len(sample):
        raise StopPilot("sample is incomplete in the training catalog")
    return sample, baseline, {name: digest for name, (_, digest) in paths.items()}


def clean_text(value):
    return value.strip() or None if isinstance(value, str) else None


def mbid(value):
    return value if isinstance(value, str) and re.fullmatch(UUID, value) else None


def project(data):
    if not isinstance(data, dict) or not mbid(data.get("id")):
        raise ValueError("missing valid recording ID")
    raw_credits = data.get("artist-credit", [])
    if not isinstance(raw_credits, list) or len(raw_credits) > 100:
        raise ValueError("invalid ordered credits")
    credits = []
    for c in raw_credits:
        if not isinstance(c, dict) or not isinstance(c.get("artist"), dict):
            raise ValueError("invalid artist credit")
        artist = c["artist"]
        credits.append({"artist_mbid": mbid(artist.get("id")), "credited_name": clean_text(c.get("name")),
                        "canonical_name": clean_text(artist.get("name"))})
    length = data.get("length")
    if length is not None and (type(length) is not int or not 0 <= length < 2**31):
        raise ValueError("invalid duration")
    return {"recording_mbid": data["id"], "title": clean_text(data.get("title")),
            "duration_ms": length, "ordered_artist_credits": credits}


def endpoint(recording):
    if not mbid(recording):
        raise StopPilot("request requires a public recording MBID")
    return f"/ws/2/recording/{recording}?inc=artist-credits&fmt=json"


def redirect_hint(location, path):
    if not location:
        return None
    target = urlsplit(urljoin(f"https://{HOST}{path}", location))
    prefix = "/ws/2/recording/"
    if target.scheme == "https" and target.netloc == HOST and target.path.startswith(prefix):
        return mbid(target.path.removeprefix(prefix))
    return None


class ResponseRejected(StopPilot):
    def __init__(self, reason, status, headers):
        super().__init__(reason)
        self.status, self.headers = status, headers


class BodyInterrupted(OSError):
    def __init__(self, status, headers):
        super().__init__("response body interrupted")
        self.status, self.headers = status, headers


def media_type(headers):
    return headers.get("Content-Type", "").split(";", 1)[0].strip().lower()


def safe_response_headers(headers):
    allowed = {}
    for name, value in (("Content-Type", media_type(headers)),
                        ("Content-Encoding", headers.get("Content-Encoding", "").strip().lower())):
        if name in headers:
            valid = len(value) <= 80 and re.fullmatch(r"[a-z0-9!#$&^_.+-]+(?:/[a-z0-9!#$&^_.+-]+)?", value)
            allowed[name] = value if valid else "invalid"
    if "Retry-After" in headers:
        value = headers["Retry-After"].strip()
        if re.fullmatch(r"[0-9]{1,10}", value):
            allowed["Retry-After"] = value
        else:
            try:
                if len(value) > 80 or not value.isascii() or not value.isprintable():
                    raise ValueError("invalid date header")
                date = parsedate_to_datetime(value)
                if date.utcoffset() != UTC.utcoffset(date):
                    raise ValueError("HTTP-date requires UTC")
                allowed["Retry-After"] = format_datetime(date.astimezone(UTC), usegmt=True)
            except (TypeError, ValueError, OverflowError):
                allowed["Retry-After"] = "invalid"
    return allowed


def transport(path, agent, timeout, max_bytes):
    def timeout_signal(_signal, _frame):
        raise TimeoutError("request deadline")
    connection = http.client.HTTPSConnection(HOST, timeout=timeout, context=ssl.create_default_context())
    previous = signal.signal(signal.SIGALRM, timeout_signal)
    signal.setitimer(signal.ITIMER_REAL, timeout)
    try:
        connection.request("GET", path, headers={"User-Agent": agent, "Accept": "application/json",
                                                 "Accept-Encoding": "identity"})
        with connection.getresponse() as response:
            status = response.status
            headers = {name: value for name in ("Location", "Retry-After", "Content-Type", "Content-Encoding")
                       if (value := response.getheader(name)) is not None}
            if status != 200 or "Retry-After" in headers:
                return status, headers, b""
            encoding = headers.get("Content-Encoding", "identity").strip().lower()
            if encoding != "identity" or media_type(headers) != "application/json":
                raise ResponseRejected("unexpected response encoding or media type", status, headers)
            try:
                payload = response.read(max_bytes + 1)
            except ssl.SSLError as exc:
                raise ResponseRejected("TLS failure during response body", status, headers) from exc
            except (OSError, http.client.HTTPException) as exc:
                raise BodyInterrupted(status, headers) from exc
            if len(payload) > max_bytes:
                raise ResponseRejected("response exceeded the byte limit", status, headers)
            return status, headers, payload
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        connection.close()


class Client:
    def __init__(self, settings, agent, journal, send=transport, clock=monotonic, pause=sleep):
        self.settings, self.agent, self.journal = settings, agent, journal
        self.send, self.clock, self.pause = send, clock, pause
        self.requests, self.previous = 0, None
        self.http_statuses, self.failures = Counter(), Counter()

    def response_event(self, request, status, headers):
        self.http_statuses[str(status)] += 1
        return {**request, "retrieved_at_utc": utc_now(), "status": status,
                "response_headers": safe_response_headers(headers)}

    def lookup(self, recording):
        path = endpoint(recording)
        for attempt in range(self.settings["transport_retries"] + 1):
            if self.requests >= self.settings["request_cap"]:
                raise StopPilot("global HTTP request cap reached")
            interval = self.settings["minimum_interval_seconds"]
            while self.previous is not None and (remaining := interval - (self.clock() - self.previous)) > 0:
                self.pause(remaining)
            self.requests += 1
            request = {"request_number": self.requests, "requested_at_utc": utc_now(),
                       "source_url": "https://" + HOST + path}
            self.journal({**request, "event": "request_start"})
            self.previous = self.clock()
            try:
                status, headers, body = self.send(path, self.agent, self.settings["request_deadline_seconds"],
                                                  self.settings["max_response_bytes"])
            except ssl.SSLError as exc:
                self.failures["tls"] += 1
                self.journal({**request, "event": "tls_failure", "retrieved_at_utc": utc_now()})
                raise StopPilot("TLS verification failure") from exc
            except ResponseRejected as exc:
                self.failures["response_limits"] += 1
                self.journal({**self.response_event(request, exc.status, exc.headers), "event": "response_rejected"})
                raise
            except (OSError, http.client.HTTPException) as exc:
                self.failures["transport"] += 1
                result = (self.response_event(request, exc.status, exc.headers) if isinstance(exc, BodyInterrupted)
                          else {**request, "retrieved_at_utc": utc_now()})
                self.journal({**result, "event": "transport_failure"})
                if attempt == self.settings["transport_retries"]:
                    raise StopPilot("transport retry exhausted") from exc
                continue
            result = self.response_event(request, status, headers)
            metadata = None
            hint = None
            if "Retry-After" in headers or status not in (200, 301, 302, 303, 307, 308, 404):
                self.failures["http_rejected_or_limited"] += 1
                self.journal({**result, "event": "stop_http"})
                raise StopPilot(f"service rejected or limited access (HTTP {status})")
            if status == 404:
                outcome = "unmatched"
            elif status == 200:
                try:
                    metadata = project(json.loads(body))
                    outcome = "direct" if metadata["recording_mbid"] == recording else "returned_id_change"
                except (ValueError, RecursionError):
                    outcome = "ambiguous"
                    self.failures["invalid_response"] += 1
            else:
                hint = redirect_hint(headers.get("Location"), path)
                outcome = "redirect_observed" if hint and hint != recording else "ambiguous"
            digest = hashlib.sha256(canonical(metadata)).hexdigest() if metadata is not None else None
            self.journal({**result, "event": outcome, "projection_sha256": digest})
            return {**request, "retrieved_at_utc": result["retrieved_at_utc"], "status": status,
                    "outcome": outcome, "redirect_target": hint, "metadata": metadata,
                    "projection_sha256": digest}
        raise AssertionError("unreachable retry loop")


def verify_private(info, mode, kind):
    if not kind(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != mode:
        raise StopPilot(f"pilot storage must be owner-only ({mode:04o})")


def private_root(path):
    if path.resolve() != path or not path.is_relative_to(Path.home().resolve()) or path.is_relative_to(ROOT):
        raise StopPilot("pilot storage must be a non-redirected path in private WSL home")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    verify_private(path.lstat(), 0o700, stat.S_ISDIR)
    return path


@contextmanager
def private_output(path, *, text=False):
    """Reserve a fresh file and check both permissions before yielding the stream."""
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        verify_private(os.fstat(directory), 0o700, stat.S_ISDIR)
        descriptor = os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                             0o600, dir_fd=directory)
        try:
            verify_private(os.fstat(descriptor), 0o600, stat.S_ISREG)
            with os.fdopen(descriptor, "w" if text else "wb", encoding="utf-8" if text else None,
                           closefd=False) as stream:
                yield stream
        finally:
            os.close(descriptor)
    finally:
        os.close(directory)


def write_private_json(path, payload):
    with private_output(path) as stream:
        stream.write(canonical(payload) + b"\n")


def approved_agent(settings):
    contact = os.environ.get(settings["contact_environment_variable"], "")
    contact_pattern = r"(?:[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|https://[^\s()]+)"
    if not re.fullmatch(contact_pattern, contact) or not contact.isascii() or len(contact) > 200:
        raise StopPilot("missing valid owner-approved contact")
    return f"MusicRecommendationAcademicPilot/1.0 ({contact})"


CREDITS = pa.list_(pa.struct([("artist_mbid", pa.string()), ("credited_name", pa.string()),
                             ("canonical_name", pa.string())]))
OUTPUT = pa.schema([
    ("requested_mbid", pa.string()), ("stratum", pa.int8()), ("request_number", pa.int16()),
    ("requested_at_utc", pa.string()), ("retrieved_at_utc", pa.string()), ("source_url", pa.string()),
    ("status", pa.int16()), ("outcome", pa.string()), ("redirect_target", pa.string()),
    ("projection_sha256", pa.string()), ("recording_mbid", pa.string()), ("title", pa.string()),
    ("duration_ms", pa.int32()), ("ordered_artist_credits", CREDITS),
])


def availability(metadata):
    metadata = metadata or {}
    credits = metadata.get("ordered_artist_credits", [])
    counts = {name: metadata.get(name) is not None for name in FIELDS[:3]}
    counts["ordered_artist_credits"] = bool(credits)
    for field in FIELDS[4:]:
        counts[field] = bool(credits) and all(credit[field] is not None for credit in credits)
    return counts


def summarize(sample, baseline, results):
    before, available, after, projected_present = (Counter() for _ in range(4))
    for row in results:
        local = baseline[row["requested_mbid"]]
        before.update({"recording_mbid": 1, "title": int(bool(local["title"])),
                       "artist_display": int(bool(local["artist"]))})
        projected_present.update({k: int(v) for k, v in availability(row["metadata"]).items()})
        present = availability(row["metadata"] if row["outcome"] == "direct" else None)
        present["artist_display"] = present["credited_name"]
        for field, value in present.items():
            known_before = (field == "recording_mbid" or (field == "title" and bool(local["title"]))
                            or (field == "artist_display" and bool(local["artist"])))
            if field in ("recording_mbid", "title", "artist_display"):
                after[field] += int(known_before or value)
            available[field] += int(value)
    return {"planned_keys": len(sample), "returned_rows": len(results), "not_completed": len(sample)-len(results),
            "outcomes": dict(Counter(row["outcome"] for row in results)),
            "before_present": dict(before), "hypothetical_after_present": dict(after),
            "all_projected_present": dict(projected_present),
            "all_projected_missing": {k: len(results)-projected_present[k] for k in FIELDS},
            "direct_candidate_present": dict(available),
            "matching_accuracy": "not_verified_pending_independent_adjudication",
            "independently_verified_redirects": 0, "coverage_denominator": len(results)}


def run(settings, agent):
    previous = os.umask(0o077)
    try:
        return _run(settings, agent)
    finally:
        os.umask(previous)


def _run(settings, agent):
    import shutil

    begin = utc_now()
    started = monotonic()
    sample, baseline, pins = frozen_inputs(settings)
    root = private_root(Path(settings["private_directory"]).expanduser())
    if shutil.disk_usage(root).free < 4 * 2**30:
        raise StopPilot("insufficient space on the private WSL volume")
    run_path = root / settings["run_id"]
    try:
        run_path.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise StopPilot("pilot already started; a second live run requires owner authorization") from exc
    verify_private(run_path.lstat(), 0o700, stat.S_ISDIR)
    cache = run_path / "cache"
    cache.mkdir(mode=0o700)
    verify_private(cache.lstat(), 0o700, stat.S_ISDIR)
    write_private_json(run_path / "selection.json", sample)
    write_private_json(run_path / "baseline.json", baseline)
    results, stop = [], None
    with private_output(run_path / "requests.jsonl", text=True) as log:
        def journal(event):
            log.write(canonical(event).decode() + "\n")
            log.flush()
            os.fsync(log.fileno())

        client = Client(settings, agent, journal)
        try:
            for stratum, key, _ in sample:
                if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss > 2 * 1024**2:
                    raise StopPilot("2 GiB pilot peak RSS exceeded")
                recording = key[5:]
                row = {"requested_mbid": recording, "stratum": stratum, **client.lookup(recording)}
                write_private_json(cache / f"{recording}.json", row)
                results.append(row)
        except StopPilot as exc:
            stop = str(exc)
        except KeyboardInterrupt:
            stop = "operator interrupted"
        except Exception as exc:
            stop = f"unexpected failure ({type(exc).__name__})"
    table = pa.Table.from_pylist([{**row, **(row["metadata"] or {})} for row in results], schema=OUTPUT)
    with private_output(run_path / "metadata.parquet") as stream:
        pq.write_table(table, stream)
    summary = summarize(sample, baseline, results)
    summary.update({"status": "stopped" if stop else "acquisition_completed_pending_adjudication",
                    "stop_reason": stop, "started_at_utc": begin, "finished_at_utc": utc_now(),
                    "elapsed_seconds": round(monotonic() - started, 2),
                    "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    "http_requests": client.requests, "http_statuses": dict(client.http_statuses),
                    "api_failures": dict(client.failures), "training_sha256": pins,
                    "phase06_lock_sha256": LOCK, "configuration_sha256": sha256(CONFIG),
                    "script_sha256": sha256(Path(__file__)), "selection_sha256": sha256(run_path / "selection.json"),
                    "parquet_sha256": sha256(run_path / "metadata.parquet"),
                    "private_artifact_bytes_before_summary": sum(p.stat().st_size for p in run_path.rglob("*")
                                                                  if p.is_file())})
    write_private_json(run_path / "manifest.json", summary)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return int(stop is not None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Run the single owner-authorized pilot")
    args = parser.parse_args()
    if not args.live:
        parser.error("live acquisition requires --live and the owner-approved contact")
    try:
        settings = config()
        agent = approved_agent(settings)
        return run(settings, agent)
    except StopPilot as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
