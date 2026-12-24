"""
This is a collection of media related functions for both images and videos
"""
import base64
from pathlib import Path

import cv2

from core.utils import ndarray_image


def encode_face_image(
    image_path: Path | str,
    bbox: tuple[int, int, int, int]
) -> str:

    image = ndarray_image(image_path)

    if image is None:
        raise ValueError(f"Could not read image: {image_path}")

    x1, y1, x2, y2 = map(int, bbox)

    # Crop the face
    face = image[y1:y2, x1:x2]

    if face.size == 0:
        raise ValueError("Invalid bounding box")

    # Encode as JPEG
    success, buffer = cv2.imencode(".jpg", face)

    if not success:
        raise ValueError("Could not encode face image")

    # Convert to Base64
    return base64.b64encode(buffer).decode("utf-8")
