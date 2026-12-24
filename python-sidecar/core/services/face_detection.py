import cv2
from pathlib import Path
from typing import List, Tuple
import numpy as np
from insightface.app import FaceAnalysis

from common.constants import APPLE_FORMATS
from core.utils import read_with_pillow
from schemas import DetectedFace

class FaceDetection:

    def __init__(
            self,
            model_name: str = "buffalo_l",
            providers: List[str] = None,
            detection_size: Tuple[int, int] = (640, 640),
    ):
        self.model_name = model_name
        self.providers = providers or ["CPUExecutionProvider"]
        self.detection_size = detection_size
        self._model: FaceAnalysis | None = None


    def _load_model(self):
        if self._model is not None:
            return
        from insightface.app import FaceAnalysis

        self._model = FaceAnalysis(
            name=self.model_name,
            providers=self.providers,
        )

        self._model.prepare(
            ctx_id=-1,
            det_size=self.detection_size,
        )

    def detect(self, image_path: Path | None = None) -> List[DetectedFace] | None:
        if image_path is None:
            raise Exception("No image path provided")
        if not image_path.exists():
            raise Exception("Image does not exist")

        self._load_model()

        if image_path.suffix.lower() in APPLE_FORMATS:
            image = read_with_pillow(image_path)
        else:
            image = cv2.imread(str(image_path))

        if image is None:
            raise Exception("Could not read image: " + str(image_path))

        detected_faces = []

        faces = self._model.get(image)

        if faces is None or not faces:
            return None

        height, width = image.shape[:2]

        for face in faces:

            embedding = face.normed_embedding.astype(np.float32)
            x1, y1, x2, y2 = map(int, face.bbox)

            bbox = (
                max(0, min(x1, width)),
                max(0, min(y1, height)),
                max(0, min(x2, width)),
                max(0, min(y2, height)),
            )

            detected_faces.append(DetectedFace(embedding=embedding, box=bbox, image_path=image_path))
        return detected_faces