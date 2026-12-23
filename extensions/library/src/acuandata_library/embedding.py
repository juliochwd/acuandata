"""A small multilingual embedding model that runs on the processor of the user, without any service.

An embedding turns a text into a list of numbers, so that texts with a similar meaning end up close together.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import threading
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import numpy as np
from numpy.typing import NDArray

from . import net
from .errors import LibraryError

Vectors = NDArray[np.float32]


@dataclass(frozen=True)
class ModelFile:
    name: str
    url: str
    sha256: str
    size: int


_REPOSITORY = (
    "https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3"
)
MODEL_NAME = "multilingual-e5-small-qint8"
MODEL_FILES = (
    ModelFile(
        "model.onnx",
        f"{_REPOSITORY}/onnx/model_qint8_avx512_vnni.onnx",
        "dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88",
        118_346_824,
    ),
    ModelFile(
        "tokenizer.json",
        f"{_REPOSITORY}/onnx/tokenizer.json",
        "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
        17_082_730,
    ),
)
MODEL_DOWNLOAD_MB = round(sum(file.size for file in MODEL_FILES) / 1e6)


class Embedder(Protocol):
    name: str
    dimension: int

    def passages(self, texts: Sequence[str]) -> Vectors: ...

    def queries(self, texts: Sequence[str]) -> Vectors: ...


def normalized(matrix: Vectors) -> Vectors:
    """Scale every row to length one, so that the similarity of two rows is their product."""
    lengths = np.linalg.norm(matrix, axis=1, keepdims=True)
    return np.asarray(matrix / np.maximum(lengths, 1e-9), dtype=np.float32)


def installed(folder: Path) -> bool:
    return all(
        (folder / file.name).is_file() and (folder / file.name).stat().st_size == file.size
        for file in MODEL_FILES
    )


def install(folder: Path) -> None:
    """Download the model once. A file is only put in place after its checksum was verified."""
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    for file in MODEL_FILES:
        target = folder / file.name
        if target.is_file() and _sha256(target) == file.sha256:
            continue
        handle, name = tempfile.mkstemp(dir=folder, suffix=".part")
        temporary = Path(name)
        os.close(handle)
        try:
            # Hugging Face hands over to its storage hosts. The checksum decides what is accepted.
            net.download(file.url, temporary, allowed=lambda host: True, limit=2 * file.size)
            if _sha256(temporary) != file.sha256:
                raise LibraryError(
                    f"The downloaded file {file.name} is damaged or was changed, so it was discarded.",
                    "Try again. If it keeps happening, report it at the issues page of AcuanData.",
                )
            temporary.replace(target)
        except OSError as error:
            raise LibraryError(
                f"The embedding model could not be downloaded ({type(error).__name__}).",
                "Check the internet connection and that huggingface.co is allowed, then try again.",
            ) from error
        finally:
            temporary.unlink(missing_ok=True)


def _sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


class E5Embedder:
    """multilingual-e5-small with 8-bit weights (MIT licence)."""

    name = MODEL_NAME
    dimension = 384

    def __init__(self, folder: Path) -> None:
        import onnxruntime
        from tokenizers import Tokenizer

        options = onnxruntime.SessionOptions()
        options.log_severity_level = 3
        try:
            self._session: Any = onnxruntime.InferenceSession(str(folder / "model.onnx"), options)
            self._tokenizer: Any = Tokenizer.from_file(str(folder / "tokenizer.json"))
        except Exception as error:  # The libraries raise their own, undocumented types.
            raise LibraryError(
                f"The embedding model cannot be opened ({type(error).__name__}).",
                f"Remove the folder {folder} and run: acuandata-library setup",
            ) from error
        self._tokenizer.enable_truncation(512)
        self._tokenizer.enable_padding(pad_id=1, pad_token="<pad>")  # noqa: S106
        self._inputs = {entry.name for entry in self._session.get_inputs()}
        self._lock = threading.Lock()

    def passages(self, texts: Sequence[str]) -> Vectors:
        return self._embed([f"passage: {text}" for text in texts])

    def queries(self, texts: Sequence[str]) -> Vectors:
        return self._embed([f"query: {text}" for text in texts])

    def _embed(self, texts: Sequence[str], batch: int = 32) -> Vectors:
        result = np.zeros((len(texts), self.dimension), dtype=np.float32)
        order = sorted(range(len(texts)), key=lambda index: len(texts[index]))  # Less padding per batch.
        with self._lock:
            for start in range(0, len(order), batch):
                chosen = order[start : start + batch]
                encoded = self._tokenizer.encode_batch([texts[index] for index in chosen])
                ids = np.array([entry.ids for entry in encoded], dtype=np.int64)
                mask = np.array([entry.attention_mask for entry in encoded], dtype=np.int64)
                feed = {"input_ids": ids, "attention_mask": mask}
                if "token_type_ids" in self._inputs:
                    feed["token_type_ids"] = np.zeros_like(ids)
                hidden = self._session.run(None, feed)[0]
                weights = mask[..., None]
                result[chosen] = (hidden * weights).sum(1) / weights.sum(1)
        return normalized(result)
