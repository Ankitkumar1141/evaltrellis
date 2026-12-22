"""Local ONNX models used for offline evaluation.

Three small open-weight models run on CPU:

* embedder  - bi-encoder for semantic retrieval
* relevance - cross-encoder that scores a (question, passage) pair
* nli       - natural language inference: does a premise entail or contradict a hypothesis

Files are pinned to a commit and loaded only from `model_dir`. The application never
downloads at request time; `python -m evaltrellis download-models` does it once.
"""

from __future__ import annotations

import hashlib
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from evaltrellis.config import get_settings


class ModelUnavailable(RuntimeError):
    """A local model is not installed, so anything that depends on it cannot be scored."""


@dataclass(frozen=True)
class ModelSpec:
    key: str
    repo: str
    revision: str
    onnx_file: str
    max_length: int

    @property
    def label(self) -> str:
        return f"{self.repo}@{self.revision[:8]}"


SPECS: dict[str, ModelSpec] = {
    "embedder": ModelSpec(
        "embedder",
        "Xenova/bge-small-en-v1.5",
        "ea104dacec62c0de699686887e3f920caeb4f3e3",
        "onnx/model_quantized.onnx",
        512,
    ),
    "relevance": ModelSpec(
        "relevance",
        "Xenova/ms-marco-MiniLM-L-6-v2",
        "a09144355adeed5f58c8ed011d209bf8ee5a1fec",
        "onnx/model_quantized.onnx",
        512,
    ),
    "nli": ModelSpec(
        "nli",
        "cross-encoder/nli-deberta-v3-small",
        "fa2804872c3b4bd748f38c0185cc85775361e735",
        "onnx/model_quint8_avx2.onnx",
        512,
    ),
}

# Label order documented in the NLI model's config.json.
NLI_CONTRADICTION, NLI_ENTAILMENT, NLI_NEUTRAL = 0, 1, 2
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def model_path(spec: ModelSpec, root: Path | None = None) -> Path:
    return (root or get_settings().model_dir) / spec.key


def is_installed(key: str) -> bool:
    spec = SPECS[key]
    folder = model_path(spec)
    return (folder / spec.onnx_file).is_file() and (folder / "tokenizer.json").is_file()


def installed_status() -> dict[str, bool]:
    return {key: is_installed(key) for key in SPECS}


# SHA-256 of the ONNX weights, tokenizer and configuration at each pinned revision.
_CHECKSUMS: dict[str, dict[str, str]] = {
    "ea104dacec62c0de699686887e3f920caeb4f3e3": {
        "onnx/model_quantized.onnx": (
            "6c9c6101a956d62dfb5e7190c538226c0c5bb9cb27b651234b6df063ee7dbfe4"
        ),
        "tokenizer.json": ("d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"),
        "config.json": ("fa73f90bf92c8cace1fbcb709626306f2bdbc9ea3e5b5f94b440df9b6aa56350"),
    },
    "a09144355adeed5f58c8ed011d209bf8ee5a1fec": {
        "onnx/model_quantized.onnx": (
            "e9d8ebf845c413e981c175bfe49a3bfa9b3dcce2a3ba54875ee5df5a58639fbe"
        ),
        "tokenizer.json": ("d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"),
        "config.json": ("d827779a72d27ae68cf878a6fc2e954542663fe21ca515d9f4783fc96be2d37e"),
    },
    "fa2804872c3b4bd748f38c0185cc85775361e735": {
        "onnx/model_quint8_avx2.onnx": (
            "03c2221313dc0c3eac9cec1f746d1319d33f2c2901fcce1c0f08f4daac9b6dae"
        ),
        "tokenizer.json": ("5124ef2ead1a10a717703bc436de7f353da76d6340e4587719b42b1693707964"),
        "config.json": ("885d0dceae8fa5c136da9209121ec9eb11160488e840de3bc1f29353674e5712"),
    },
}


def _matches(path: Path, checksum: str) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest() == checksum


def _download_file(spec: ModelSpec, name: str, folder: Path, echo: Any) -> None:
    from huggingface_hub import hf_hub_download
    from huggingface_hub.errors import HfHubHTTPError, LocalEntryNotFoundError

    expected = _CHECKSUMS[spec.revision][name]
    target = folder / name
    if _matches(target, expected):
        return
    for attempt in range(4):
        try:
            hf_hub_download(
                spec.repo,
                name,
                revision=spec.revision,
                local_dir=folder,
                force_download=target.exists(),
            )
            if _matches(target, expected):
                return
            raise ValueError(f"Checksum mismatch for {spec.key}/{name}")
        except (HfHubHTTPError, LocalEntryNotFoundError) as exc:
            error = exc.__cause__ if isinstance(exc, LocalEntryNotFoundError) else exc
            response = getattr(error, "response", None)
            status = getattr(response, "status_code", None)
            if attempt == 3 or status not in (None, 408, 429, 500, 502, 503, 504):
                raise
            delay = 60 * (attempt + 1)
            retry_after = getattr(response, "headers", {}).get("Retry-After", "")
            if retry_after.isdigit():
                delay = max(delay, int(retry_after))
            if delay > 600:
                raise
            echo(f"{spec.key}/{name}: download unavailable, retrying in {delay}s")
            time.sleep(delay)


def download_all(echo: Any = print) -> None:
    for spec in SPECS.values():
        folder = model_path(spec)
        for name in (spec.onnx_file, "tokenizer.json", "config.json"):
            _download_file(spec, name, folder, echo)
        echo(f"{spec.key}: {spec.label} -> {folder}")


class _OnnxModel:
    def __init__(self, spec: ModelSpec) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        if not is_installed(spec.key):
            raise ModelUnavailable(
                f"Local model '{spec.key}' is not installed. "
                "Run: python -m evaltrellis download-models"
            )
        folder = model_path(spec)
        options = ort.SessionOptions()
        options.log_severity_level = 3
        # Each model has its own threads. If idle ones spin, the models starve each other and
        # an evaluation takes about ten times longer.
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        self.session = ort.InferenceSession(
            str(folder / spec.onnx_file), options, providers=["CPUExecutionProvider"]
        )
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_truncation(spec.max_length)
        pad = "[PAD]"
        self.tokenizer.enable_padding(pad_id=self.tokenizer.token_to_id(pad) or 0, pad_token=pad)
        self.inputs = {item.name for item in self.session.get_inputs()}

    def run(self, batch: list[Any]) -> tuple[np.ndarray, np.ndarray]:
        encoded = self.tokenizer.encode_batch(batch)
        mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        feed = {
            "input_ids": np.array([e.ids for e in encoded], dtype=np.int64),
            "attention_mask": mask,
            "token_type_ids": np.array([e.type_ids for e in encoded], dtype=np.int64),
        }
        output = self.session.run(None, {k: v for k, v in feed.items() if k in self.inputs})[0]
        return np.asarray(output), mask


_loaded: dict[str, _OnnxModel] = {}
_lock = threading.Lock()


def _get(key: str) -> _OnnxModel:
    with _lock:
        if key not in _loaded:
            _loaded[key] = _OnnxModel(SPECS[key])
        return _loaded[key]


def _batched(items: list[Any], size: int) -> list[list[Any]]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def embed(texts: list[str], *, is_query: bool = False) -> np.ndarray:
    """Return L2-normalised embeddings, one row per text."""
    if not texts:
        return np.zeros((0, 384), dtype=np.float32)
    model = _get("embedder")
    rows = []
    for batch in _batched([QUERY_PREFIX + t if is_query else t for t in texts], 16):
        hidden, _ = model.run(batch)
        rows.append(hidden[:, 0])  # bge uses the [CLS] token
    matrix = np.vstack(rows).astype(np.float32)
    return matrix / np.clip(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-9, None)


def relevance(pairs: list[tuple[str, str]]) -> list[float]:
    """Probability-like relevance (0..1) of each passage to its question."""
    if not pairs:
        return []
    model = _get("relevance")
    scores: list[float] = []
    for batch in _batched(pairs, 16):
        logits, _ = model.run(batch)
        scores += (1 / (1 + np.exp(-logits[:, 0].astype(np.float64)))).tolist()
    return scores


def nli(pairs: list[tuple[str, str]]) -> np.ndarray:
    """Class probabilities [contradiction, entailment, neutral] per (premise, hypothesis).

    Pairs run one at a time. The model is compressed, and in a shared batch the other pairs
    change its answer: one wrong claim scored 0.97 in a batch and 0.59 alone. It is not slower.
    """
    if not pairs:
        return np.zeros((0, 3))
    model = _get("nli")
    rows = []
    for pair in pairs:
        logits, _ = model.run([pair])
        logits = logits.astype(np.float64)
        exp = np.exp(logits - logits.max(axis=1, keepdims=True))
        rows.append(exp / exp.sum(axis=1, keepdims=True))
    return np.vstack(rows)
