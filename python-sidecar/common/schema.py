import hashlib
import logging
import struct
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import List

import numpy as np
from pydantic import BaseModel, computed_field, field_validator, ConfigDict

from common.constants import FMT
from core.utils import make_thumbnail_base64
from media import encode_face_image

class Person(BaseModel):
    id: int
    name: str
    thumbnail: str | None = None
    count: int

    @computed_field
    @property
    def display_name(self) -> str:
        if self.name:
            words = self.name.replace("_", " ").title().split(" ")
            return " ".join(word for word in words if word.strip() != "")
        else:
            return ""

class PersonSearchResult(BaseModel):
    id: int
    name: str

    @computed_field
    @property
    def display_name(self) -> str:
        if self.name:
            words = self.name.replace("_", " ").title().split(" ")
            return " ".join(word for word in words if word.strip() != "")
        else:
            return ""

@dataclass
class DetectedFace:
    image_path: Path
    embedding: np.ndarray
    bbox: tuple[int, int, int, int]

@dataclass
class PersonMatch:
    person_id: int = None
    name: str = None
    similarity: float = 0.0

    @computed_field
    @property
    def display_name(self) -> str:
        if self.name:
            words = self.name.replace("_", " ").title().split(" ")
            return " ".join(word for word in words if word.strip() != "")
        else:
            return ""

class FaceAnalysisResult(BaseModel):
    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)
    review_id: int | None = None
    frame_hash: str
    image_path: str
    bbox: tuple[int, int, int, int]
    embedding: np.ndarray | None = None
    match: PersonMatch | None

    @property
    def is_recognised(self) -> bool:
        return self.match is not None

    @computed_field
    @property
    def base64_thumbnail(self) -> str|None:
        try:
            return encode_face_image(image_path=self.image_path, bbox=self.bbox)
        except Exception: # noqa
            logging.getLogger(__name__).exception(f"Failed to encode face image: {Path(self.image_path).name}. BBOX: {self.bbox} Error: {traceback.format_exc()}")

            return None

    @computed_field
    @property
    def box_hash(self) -> str:
        coords = struct.pack(FMT, *self.bbox)
        payload = f"{self.frame_hash}:".encode() + coords
        return hashlib.sha256(payload).hexdigest()

    @field_validator("embedding", mode="before")
    @classmethod
    def coerce_array(cls, v):
        return np.asarray(v)

class ScanJobResult(BaseModel):
    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)
    
    job_id: str | None
    found: bool
    input_path: str | None
    media_count: int = 0
    face_count: int = 0
    known_count: int = 0
    unknown_count: int = 0
    detections: List[FaceAnalysisResult] | None = None

    @computed_field
    @property
    def input_thumbnail(self) -> str|None:
        try:
            base64_str = make_thumbnail_base64(self.input_path, (200,200))
            return f"data:image/jpeg;base64,{base64_str}"
        except Exception: # noqa
            return None