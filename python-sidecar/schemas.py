import typing
from pathlib import Path

from numpy import ndarray, dtype, integer, floating
from pydantic import BaseModel, ConfigDict, Field


class SharedModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True)

class DetectedFace(SharedModel):
    # face: ndarray = Field(..., alias="face")
    embedding: ndarray = Field(..., alias="embedding")
    box: typing.Tuple[int, int, int, int] = Field(..., alias="box")
    image_path: Path | None = Field(default=None, alias="image_path")

class FacesGrouped(SharedModel):
    id: str = Field(..., alias="id")
    name: str = Field(..., alias="name")
    cover_image: str = Field(..., alias="cover_image")
    count: int = Field(..., alias="count")


class ScanConfig(SharedModel):
    similarity_threshold: float = Field(alias="similarity_threshold", default=0.52)
    frame_step_fps: float = Field(alias="frame_step_fps", default=1.5)
    recursive: bool = Field(alias="recursive", default=False)