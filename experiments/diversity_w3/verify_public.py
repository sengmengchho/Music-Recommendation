"""Public-only W3 manifest verification. No private path resolution."""
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
LOCK = "configs/diversity_w3_execution.json"
V1 = "configs/diversity_v1.json"
E01 = "configs/novel_discovery_d02_e01_execution.json"
PREFIX = "reports/phase06a/novel_discovery_d02_"


def require(ok):
    if not ok:
        raise ValueError("W3 public integrity failure")


def digest(path):
    require(path.resolve() == path and path.is_file())
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(name):
    return json.loads((ROOT / name).read_bytes())


def verify(anchor):
    require(digest(ROOT / LOCK) == anchor)
    lock = read(LOCK)
    require(lock["live_authorized"] is False and lock["positional_inputs"] == [])
    for name, expected in lock["files"].items():
        require(not Path(name).is_absolute() and ".." not in Path(name).parts)
        require(digest(ROOT / name) == expected)
    v1, archive = read(V1), read(E01)
    require(len(v1["files"]) == 16 and len(archive["files"]) == 176)
    for pins in (v1["files"], archive["files"]):
        require(pins.items() <= lock["files"].items())
    require(archive["private_sha256"] == read("configs/novel_discovery_d01.json")["private_sha256"])
    require(len(archive["private_sha256"]) == 27)
    require(archive["anchors"]["denominators"]["frozen"] == lock["support"])
    for arm in ("h03","item_knn","frozen"):
        require(archive["anchors"]["combined_ranking_sha256"][arm] == v1["reference_sha256"][arm])
    receipt = read(PREFIX+"verification_receipt.json")
    run = read(PREFIX+"run_record.json")
    approval = read(PREFIX+"e01_live_approval.json")
    require(approval["execution_sha256"] == run["execution_sha256"] ==
            receipt["execution_sha256"] == lock["files"][E01])
    require(receipt["run_record_sha256"] == lock["files"][PREFIX+"run_record.json"])
    require(receipt["public_projection_sha256"] == lock["files"][PREFIX+"results.json"])
    require(receipt["evidence_sha256"] == run["evidence_sha256"] == lock["future_evidence_sha256"])
    require(receipt["verifier_exit"] == run["exit_code"] == 0 and receipt["quality"] is False)
    require(all(receipt[k] is True for k in ("paired_statistics_exact","decision_exact",
                                             "archive_checks_passed","aggregate_reconciliation")))
    require(sys.version_info[:3] == (3,12,9))
    require(digest(Path(sys.executable).resolve()) == v1["python_sha256"] ==
            archive["python_sha256"] == lock["python_sha256"])
    require(digest(Path("/usr/lib/x86_64-linux-gnu/libseccomp.so.2").resolve()) ==
            archive["seccomp_sha256"] == lock["seccomp_sha256"])
    deps = dict(line.split("==") for line in (ROOT/"requirements.lock").read_text().splitlines() if line)
    require(len(deps) == 128 and all(version(k)==v for k,v in deps.items()))
    print("Public pins",len(lock["files"]),"versions",len(deps),"chain matched; private files unopened")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--sha256",required=True)
    verify(parser.parse_args().sha256)
