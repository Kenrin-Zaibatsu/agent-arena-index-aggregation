"""Stage B input boundaries, exercised without importing the estimator."""
from __future__ import annotations

import shutil

import pytest

import stage_b


@pytest.mark.parametrize("suffix", [b"extra\t1\t" + b"0" * 64 + b"\ttest\n", b"\xff"],
                         ids=["extra-row", "invalid-utf8"])
def test_stage_b_rejects_an_edited_manifest(tmp_path, monkeypatch, suffix):
    """Even a valid extra row must fail, and the check must precede decoding."""
    manifest = tmp_path / "MANIFEST.tsv"
    manifest.write_bytes(stage_b.MANIFEST.read_bytes() + suffix)
    monkeypatch.setattr(stage_b, "MANIFEST", manifest)
    with pytest.raises(stage_b.StageBError, match="MANIFEST.tsv is not the pinned list"):
        stage_b.check_sources()


def test_stage_b_ignores_unlisted_parquets(tmp_path, monkeypatch):
    """A compatible extra file beside either input must not add observations."""
    monkeypatch.setattr(stage_b, "RELEASE", tmp_path)
    for name in ("SESSIONS_FILE", "OUTCOMES_FILE"):
        original = getattr(stage_b, name)
        path = tmp_path / "data" / original.parent.name / original.name
        path.parent.mkdir(parents=True)
        shutil.copyfile(original, path)
        shutil.copyfile(original, path.with_name("extra.parquet"))
        monkeypatch.setattr(stage_b, name, path)

    sessions, outcomes = stage_b.read_release_tables()
    assert list(sessions) == ["session_id", "date", "model"]
    assert len(sessions) == sessions["session_id"].nunique() == 10_000
    assert len(outcomes) == 160_092
    assert outcomes["session_id"].nunique() == 9_980
