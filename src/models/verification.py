"""Verification rules shared by reload tests and the standalone benchmark."""


def assert_same_ranking(saved, reloaded):
    for key in ("scope", "ranking_sha256", "protocols"):
        if saved[key] != reloaded[key]:
            raise ValueError(f"Reloaded validation changed {key}")
