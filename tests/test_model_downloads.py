"""Verify offline reuse and retry behavior without contacting Hugging Face."""

from types import SimpleNamespace

import huggingface_hub
import pytest
from huggingface_hub.errors import LocalEntryNotFoundError

from evaltrellis.engine import local_models as lm


@pytest.fixture
def model_file(monkeypatch, tmp_path):
    spec = lm.SPECS["embedder"]
    # SHA-256 for the three ASCII bytes abc.
    digest = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    monkeypatch.setitem(lm._CHECKSUMS, spec.revision, {"config.json": digest})
    return spec, tmp_path / "config.json"


def test_cached_file_needs_no_network(monkeypatch, model_file):
    spec, path = model_file
    path.write_bytes(b"abc")
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", lambda *a, **kw: pytest.fail())
    lm._download_file(spec, path.name, path.parent, print)


def test_rate_limit_honors_retry_after(monkeypatch, model_file):
    spec, path = model_file
    waits = []
    calls = []

    class RateLimited(Exception):
        response = SimpleNamespace(status_code=429, headers={"Retry-After": "91"})

    def fetch(repo, name, **kwargs):
        calls.append((repo, name, kwargs["revision"]))
        if len(calls) == 1:
            raise LocalEntryNotFoundError("HEAD failed") from RateLimited()
        path.write_bytes(b"abc")

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", fetch)
    monkeypatch.setattr(lm.time, "sleep", waits.append)
    lm._download_file(spec, path.name, path.parent, print)
    assert waits == [91]
    assert calls == [(spec.repo, path.name, spec.revision)] * 2


def test_reject_corrupt_replacement(monkeypatch, model_file):
    spec, path = model_file
    path.write_bytes(b"stale")

    def fetch(*args, **kwargs):
        assert kwargs["force_download"]
        path.write_bytes(b"corrupt")

    monkeypatch.setattr(huggingface_hub, "hf_hub_download", fetch)
    with pytest.raises(ValueError, match="Checksum mismatch"):
        lm._download_file(spec, path.name, path.parent, print)
