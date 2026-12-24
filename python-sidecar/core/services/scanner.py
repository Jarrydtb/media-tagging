from pathlib import Path
from collections.abc import Iterable
from typing import List

from numpy import rec
from sqlalchemy.orm import Session

from common.constants import IMAGE_EXTENSIONS
from common.schema import FaceAnalysisResult
from core.database import Database, ReviewQueueModel
from core.database.repositories.review_repository import ReviewRepository
from core.utils import calculate_frame_hash
from .face_detection import FaceDetection
from .face_recognise import FaceRecogniser


class Scanner:

    def __init__(self, detector: FaceDetection, recogniser: FaceRecogniser):
        self.detector = detector
        self.recogniser = recogniser

    def resolve_paths(self, paths: Path | Iterable[Path | str]) -> list[Path | str]:
        return self._resolve_paths(paths)

    @staticmethod
    def _resolve_paths(paths: Path | str | Iterable[Path | str]) -> list[Path]:

        if isinstance(paths, (str, Path)):
            paths = [paths]

        resolved = []

        for path in paths:
            path = Path(path)

            if not path.exists():
                raise FileNotFoundError(path)

            if path.is_dir():
                resolved.extend(
                    file
                    for file in path.rglob("*")
                        if file.is_file() and file.suffix.lower() in IMAGE_EXTENSIONS
                )
            elif path.is_file():
                if path.suffix.lower() not in IMAGE_EXTENSIONS:
                    raise ValueError(f"Unsupported image format: {path}")
                resolved.append(path)

        # Remove duplicate paths while preserving order.
        return list(dict.fromkeys(path.resolve() for path in resolved))

    def scan_image(self, path: Path|str) -> list[FaceAnalysisResult]:
        results = []
        # Ensure path is a Path object
        path = Path(path)
        # Detect faces in image
        detected_faces = self.detector.detect(path)

        if detected_faces is None:
            return []

        # Calculate frame hash
        frame_hash = calculate_frame_hash(path)

        for face in detected_faces:
            match = self.recogniser.recognise(face.embedding)

            results.append(
                FaceAnalysisResult(
                    image_path=str(path),
                    bbox=face.box,
                    embedding=face.embedding,
                    match=match,
                    frame_hash=frame_hash
                )
            )
        return results

    def scan(self, paths: Path | str | Iterable[Path | str]) -> List[FaceAnalysisResult]:
        media_paths = self._resolve_paths(paths)
        results = []
        for media_path in media_paths:
            faces = self.scan_image(media_path)
            results.extend(faces)
        return results

    @staticmethod
    def save_review_results(job_id: str, results: list[FaceAnalysisResult], database: Database) -> List[ReviewQueueModel]:
        review_repo = ReviewRepository()
        with database.get_session() as session:
            recs = []
            for result in results:
                review_item = review_repo.create(
                    session,
                    job_id=job_id,
                    frame_hash=result.frame_hash,
                    box_hash=result.box_hash,
                    bbox=result.bbox,
                    embedding=result.embedding,
                    person_id=result.match.person_id if result.match else None,
                    best_similarity=(
                        result.match.similarity if result.match else None
                    ),
                    source_path=result.image_path
                )
                session.commit()
                recs.append(review_item)
        return recs
