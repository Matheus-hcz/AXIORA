"""Download dos modelos oficiais do MediaPipe, com conferência do conteúdo."""

from __future__ import annotations

import hashlib
import os
import pathlib
import urllib.request
from dataclasses import dataclass

BASE_URL = "https://storage.googleapis.com/mediapipe-models/"
MODELS_DIR = pathlib.Path("models")


@dataclass(frozen=True)
class Model:
    filename: str
    path: str
    sha256: str


POSE = Model(
    "pose.task",
    "pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task",
    "5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1",
)
PERSON = Model(
    "person.tflite",
    "object_detector/efficientdet_lite0/int8/1/efficientdet_lite0.tflite",
    "0720bf247bd76e6594ea28fa9c6f7c5242be774818997dbbeffc4da460c723bb",
)


def _matches(data: bytes, model: Model) -> bool:
    return hashlib.sha256(data).hexdigest() == model.sha256


def download(model: Model, folder: pathlib.Path) -> bool:
    """Devolve `False` se o arquivo certo já estava na pasta."""
    target = folder / model.filename
    if target.is_file():
        if _matches(target.read_bytes(), model):
            return False
        raise FileExistsError(f"{target} já existe e é outro modelo. Mova o arquivo e tente de novo.")
    with urllib.request.urlopen(BASE_URL + model.path, timeout=60) as response:
        data = response.read()
    if not _matches(data, model):
        raise RuntimeError(f"o download de {model.filename} veio incompleto ou diferente do esperado.")
    folder.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    partial.write_bytes(data)
    os.replace(partial, target)
    return True
