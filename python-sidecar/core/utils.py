import base64
import hashlib
import mimetypes
from pathlib import Path
from typing import Tuple

import matplotlib.pyplot as plt
import cv2
import numpy as np
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

from common.constants import VIDEO_EXTENSIONS, MediaKind, IMAGE_EXTENSIONS, APPLE_FORMATS

register_heif_opener()

def sniff_media_kind(path: Path) -> MediaKind:
    """Read only the first 64 bytes to identify common image/video containers."""
    try:
        with path.open("rb") as fh:
            header = fh.read(64)
    except OSError:
        return "unknown"

    if header.startswith(b"\xff\xd8\xff"):
        return "image"  # JPEG
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image"  # PNG
    if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
        return "image"  # WebP
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return "image"  # TIFF
    if header.startswith(b"\x1a\x45\xdf\xa3"):
        return "video"  # Matroska / WebM
    if header.startswith(b"RIFF") and header[8:12] == b"AVI ":
        return "video"  # AVI
    if len(header) >= 12 and header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand in {b"heic", b"heix", b"hevc", b"mif1", b"msf1", b"avif"}:
            return "image"
        return "video"  # MP4 / MOV / M4V
    return "unknown"

def _mime_kind(path: Path) -> MediaKind:
    if not path.suffix:
        return "unknown"
    mime_type, _ = mimetypes.guess_type(path.name)
    if not mime_type:
        return "unknown"
    if mime_type.startswith("image/"):
        return "image"
    if mime_type.startswith("video/"):
        return "video"
    return "unknown"

def is_image(path: Path) -> bool:
    ext = path.suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        return True
    if ext in VIDEO_EXTENSIONS:
        return False
    mm = _mime_kind(path)
    if mm == "unknown":
        return sniff_media_kind(path) == "image"
    return mm =="image"

def is_video(path: Path) -> bool:
    ext = path.suffix.lower()
    if ext in VIDEO_EXTENSIONS:
        return True
    if ext in IMAGE_EXTENSIONS:
        return False
    mm = _mime_kind(path)
    if mm == "unknown":
        return sniff_media_kind(path) == "video"
    return mm =="video"

def calculate_frame_hash(path: Path) -> str:
    hasher = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            hasher.update(chunk)

    return hasher.hexdigest()

def crop_to_base64(img_path, box):
  """Crops a face from the image and converts it to a base64 data URL."""
  img = cv2.imread(img_path)
  x1, y1, x2, y2 = max(0, box[0]), max(0, box[1]), box[2], box[3]
  face_crop = img[y1:y2, x1:x2]

  if face_crop.size == 0:
    return ""

  # Encode face crop as a JPEG in memory
  success, encoded_image = cv2.imencode(".jpg", face_crop)
  if not success:
    return ""

  # Convert to base64 string
  base64_str = base64.b64encode(encoded_image).decode("utf-8")
  return f"data:image/jpeg;base64,{base64_str}"

def crop_to_bytes(img_path, box):
  """Crops a face from the image and converts it to a base64 data URL."""
  img = cv2.imread(img_path)
  x1, y1, x2, y2 = max(0, box[0]), max(0, box[1]), box[2], box[3]
  face_crop = img[y1:y2, x1:x2]

  if face_crop.size == 0:
    return None

  # Encode face crop as a JPEG in memory
  success, encoded_image = cv2.imencode(".jpg", face_crop)
  if not success:
    return None

  return np.asarray(encoded_image, dtype=np.float32).tobytes()

def show_face_crop_test(face_crop_bgr):
    """
    Pass your cropped numpy array here to view it instantly with Matplotlib.
    """
    if face_crop_bgr is None or face_crop_bgr.size == 0:
        raise Exception("Invalid face crop provided.")

    # OpenCV loads images as BGR, but Matplotlib expects RGB
    face_crop_rgb = cv2.cvtColor(face_crop_bgr, cv2.COLOR_BGR2RGB)

    plt.figure(figsize=(10, 10))
    plt.imshow(face_crop_rgb)
    plt.axis("off")
    plt.title("Face Crop Debug View")
    plt.show()

def blob_to_ndarray(blob: bytes) -> np.ndarray:
    return np.frombuffer(blob, dtype=np.float32).copy()

def bytes_to_base64(b: bytes) -> str|None:
    return base64.b64encode(b).decode("utf-8") if b is not None else None

def normalise_name(name: str) -> str:
    first = name.lower().replace(" ", "_").replace(".", "_")
    parts = first.split("_")
    stripped = "_".join(i for i in parts if i.strip() != "")
    return stripped

def _resize_keep_aspect(frame, max_size: tuple[int, int]):
    h, w = frame.shape[:2]
    max_w, max_h = max_size
    scale = min(max_w / w, max_h / h, 1.0)
    if scale == 1.0:
        return frame
    new_size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
    interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR
    return cv2.resize(frame, new_size, interpolation=interp)


def _encode_base64(frame, ext: str = ".jpg", quality: int = 82) -> str:
    params = (
        [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        if ext.lower() in (".jpg", ".jpeg")
        else [int(cv2.IMWRITE_WEBP_QUALITY), quality]
        if ext.lower() == ".webp"
        else []
    )
    ok, buf = cv2.imencode(ext, frame, params)
    if not ok:
        raise RuntimeError(f"cv2.imencode failed for {ext}")
    return base64.b64encode(buf.tobytes()).decode("ascii")

def make_thumbnail_base64(
        path: Path|str,
        size: Tuple[int, int] = (200, 200),
        frame_index: int = 0,
        ext: str = ".jpg",
        quality: int = 82
) -> str:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{path} does not exist")
    if is_video(path):
        cap = cv2.VideoCapture(str(path))
        try:
            if not cap.isOpened():
                raise RuntimeError(f"Failed to open video: {path}")
            if frame_index > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
            ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError(f"Failed to read frame {frame_index} from {path}")
        finally:
            cap.release()
    elif is_image(path):
        frame = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if frame is None:
            raise RuntimeError(f"Failed to read image: {path}")
    else:
        raise TypeError("Invalid media type")

    thumb = _resize_keep_aspect(frame, size)
    return _encode_base64(thumb, ext=ext, quality=quality)

def read_with_pillow(image_path: str|Path) -> np.ndarray|None:
    image_path = Path(image_path)

    if not image_path.exists():
        return None

    with Image.open(image_path) as image:
        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        return cv2.cvtColor(
            np.asarray(image),
            cv2.COLOR_RGB2BGR,
        )


def ndarray_image(image_path: str|Path) -> np.ndarray:
    image_path = Path(image_path)
    if not image_path.exists():
        raise FileNotFoundError(f"{image_path} does not exist")
    if image_path.suffix.lower() in APPLE_FORMATS:
        return read_with_pillow(image_path)
    return cv2.imread(str(image_path))
