"""Offline collector regression tests; no live requests."""
import gzip
import json
import urllib.error
import pytest
from latentbench import collect

def field(description=""):
    return dict(label="Name", description=description, required=True,
                api_name="question_1", type="input_text", options=[])

def test_v2_identity_includes_description_and_api_name():
    a = field()
    assert collect.form_hash_v2([a]) != collect.form_hash_v2([field("Given")])
    assert collect.form_hash_v2([a]) != collect.form_hash_v2([dict(a, api_name="question_2")])
    assert collect.form_hash_v2([a]) == collect.form_hash_v2([dict(reversed(list(a.items())))])

@pytest.mark.parametrize("code", [401, 403, 429])
def test_access_restrictions_stop_without_retry(monkeypatch, code):
    calls = []
    def denied(req, **kwargs):
        calls.append(req)
        raise urllib.error.HTTPError(req.full_url, code, "denied", {}, None)
    monkeypatch.setattr(collect.urllib.request, "urlopen", denied)
    with pytest.raises(PermissionError):
        collect._get(collect.API)
    assert len(calls) == 1

def test_snapshot_provenance_and_no_overwrite(monkeypatch, tmp_path):
    monkeypatch.setattr(collect, "snapshot_board", lambda *a: [
        dict(board="a", vendor="greenhouse", hash_version=2,
             source_api=collect.API, form_hash=collect.form_hash_v2([field()]),
             fields=[field()])])
    p = collect.run(["a"], tmp_path, date="2026-12-25")
    with gzip.open(p, "rt") as f:
        r = json.loads(f.readline())
    assert r["snapshot_date"] == "2026-12-25"
    assert r["hash_version"] == 2 and r["source_api"] == collect.API
    before = p.read_bytes()
    with pytest.raises(FileExistsError):
        collect.run(["a"], tmp_path, date="2026-12-25")
    assert p.read_bytes() == before

def test_rate_limit_does_not_publish_partial_snapshot(monkeypatch, tmp_path):
    def denied(*a):
        raise PermissionError("429")
    monkeypatch.setattr(collect, "snapshot_board", denied)
    with pytest.raises(PermissionError):
        collect.run(["a"], tmp_path, date="2026-12-25")
    assert not (tmp_path / "2026-12-25.jsonl.gz").exists()
