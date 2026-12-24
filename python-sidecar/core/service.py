import base64
import struct
from datetime import datetime, timezone
import logging
import traceback
from pathlib import Path
from typing import List

from application.task_manager import TaskContext
from common.constants import FMT
from common.schema import PersonSearchResult, PersonMatch, Person, ScanJobResult, FaceAnalysisResult
from media import encode_face_image
from core.database import ReviewQueueModel, Database
from core.services import FaceDetection, FaceRecogniser, Scanner
from core.database.repositories.face_repository import FaceRepository
from core.database.repositories.people_repository import PeopleRepository
from core.database.repositories.review_repository import ReviewRepository
from core.people import PeopleService
from core.utils import normalise_name, bytes_to_base64, blob_to_ndarray


class Service:

    def __init__(self, database_path):
        self.database = Database(Path(database_path))
        self.database.initialise()
        self.detector = FaceDetection()
        self.people = PeopleService(database=self.database)
        self.recogniser = FaceRecogniser(database=self.database)
        self.scanner = Scanner(
            detector=self.detector,
            recogniser=self.recogniser,
        )
        self.logger = logging.getLogger(__name__)

    def scan(self, paths: List[Path], job_id: str = None) -> List[FaceAnalysisResult]:
        results = self.scanner.scan(paths)
        logging.getLogger("Recognised count: %d" % sum(1 for i in results if i.match is not None))
        result_dict = {i.box_hash: i for i in results}
        records = self.scanner.save_review_results(job_id, results, self.database)
        for i in records:
            key = i.box_hash
            res = result_dict.get(key)
            if res is None:
                continue
            res.review_id = i.id
            result_dict[key] = res

        logging.getLogger(__name__).debug("Stored %d records", len(records))
        return list(result_dict.values())

    def fetch_scan_result(self, job_id: str) -> ScanJobResult:
        with self.database.get_session() as session:
            rev = ReviewRepository.get_by_job_id(session=session, job_id=job_id)
            if len(rev) == 0:
                return ScanJobResult(job_id=job_id, input_path=None, found=False)
            res = self.make_scan_response(rev)
            total = len(res)
            known = sum(1 for i in res if i.match is not None)
            return ScanJobResult(
                job_id=job_id,
                found=True,
                input_path="",
                media_count=len(set(i.image_path for i in res)),
                face_count=total,
                known_count=known,
                unknown_count=total - known,
                detections=res if total > 0 else []
            )

    @staticmethod
    def make_scan_response(items: List[ReviewQueueModel]) -> List[FaceAnalysisResult]:
        def construct_person(item: ReviewQueueModel) -> PersonMatch | None:
            p = item.person
            if p is None:
                return None
            return PersonMatch(person_id=p.id, similarity=item.best_similarity, name=p.name)

        return [
            FaceAnalysisResult(
                review_id=i.id,
                frame_hash=i.frame_hash,
                image_path=i.source_path,
                bbox=struct.unpack(FMT, i.box),
                match=construct_person(i)
            )
            for i in items
        ]

    def search_people(self, name: str, limit: int) -> List[PersonSearchResult]:
        with self.database.get_session() as session:
            return PeopleRepository.search_people(session=session, name=name, limit=limit)

    def create_person_from_face(self, name: str, review_id: int) -> PersonSearchResult:
        with self.database.get_session() as session:
            try:
                rev = ReviewRepository.get(session=session, review_id=review_id)
                if rev is None:
                    raise ValueError("No such review found")
                normalized_name = normalise_name(name)
                p = PeopleRepository.get_by_name(session=session, name=normalized_name)
                if p is not None:
                    raise ValueError("Person already exists")
                person = PeopleRepository.create(session=session, name=normalized_name)
                tn = encode_face_image(image_path=rev.source_path, bbox=struct.unpack(FMT, rev.box))
                FaceRepository.create(session=session, person_id=person.id, embedding=rev.embedding_blob, thumbnail=base64.b64decode(tn))
                # Update review model data
                rev.is_reviewed = True
                rev.suggested_person_id = person.id
                rev.reviewed_at = datetime.now(timezone.utc)
                rev.best_similarity = 1.0
                return PersonSearchResult(id=person.id, name=person.name)
            except: # noqa
                session.rollback()
                raise Exception("Person creation failed")
            finally:
                session.commit()

    def register_faces(self, name: str, paths) -> int:
        if not name.strip():
            raise ValueError("Person name cannot be empty")

        image_paths = self.scanner.resolve_paths(paths)

        if not image_paths:
            raise ValueError("No valid images found")

        detected_faces = []

        for image_path in image_paths:
            detected = self.detector.detect(image_path)
            if detected is not None:
                detected_faces.extend(detected)

        if not detected_faces:
            return 0

        return self.people.register_reference_faces(
            name=name,
            faces=detected_faces,
        )

    def accept_match(self, review_id: int) -> bool:
        """Approve match given in review model"""
        with self.database.get_session() as session:
            try:
                rev = ReviewRepository.get(session=session, review_id=review_id)
                if rev is None:
                    raise ValueError("No such review found")
                pid = rev.suggested_person_id
                FaceRepository.create(session=session, person_id=pid, embedding=rev.embedding_blob, thumbnail=rev.thumbnail_blob)
                rev.is_reviewed = True
                rev.reviewed_at = datetime.now(timezone.utc)
            except:  # noqa
                session.rollback()
                raise Exception("Person creation failed")
            finally:
                session.commit()
                return True

    def assign_person(self, review_id: int, person_id) -> bool:
        """Assign person to review item"""
        with self.database.get_session() as session:
            try:
                self.logger.debug("Assigning person to review item")
                rev = ReviewRepository.get(session=session, review_id=review_id)
                self.logger.debug("Review item: " + str(rev.id) if rev is not None else None)
                if rev is None:
                    raise ValueError("No such review found")
                person = PeopleRepository.get(session=session, person_id=person_id)
                self.logger.debug("Person item: " + str(person.id) if person is not None else None)
                if person is None:
                    raise ValueError("Person not found")
                if rev.rejected_person_id != rev.suggested_person_id:
                    rev.rejected_person_id = rev.suggested_person_id
                self.logger.debug("Creating face reference")
                FaceRepository.create(session=session, person_id=person_id, embedding=rev.embedding_blob, thumbnail=rev.thumbnail_blob)
                rev.is_reviewed = True
                rev.reviewed_at = datetime.now(timezone.utc)
            except Exception:  # noqa
                self.logger.error("Failed to assign person to review item: ", traceback.format_exc())
                session.rollback()
                raise Exception("Person creation failed")
            finally:
                session.commit()
                return True

    def fetch_queue(self, limit: int = 10, offset: int = 0) -> List[FaceAnalysisResult]:
        with self.database.get_session() as session:
            try:
                self.logger.debug("Fetching queue with limit: " + str(limit) + " and offset: " + str(offset))
                rev = ReviewRepository.list_pending(session=session, limit=limit, offset=offset)
                return self.make_scan_response(rev)
            except:
                raise Exception("Something went wrong. Error: {}".format(traceback.format_exc()))

    def queue_rescan(self, task_context: TaskContext) -> List[FaceAnalysisResult]:
        with self.database.get_session() as session:
            try:
                self.logger.debug("Rescanning queued items")
                pending: List[ReviewQueueModel] = ReviewRepository.list_pending_all(session=session)
                total = len(pending)
                for index, item in enumerate(pending, start=1):

                    if task_context:
                        task_context.raise_if_cancelled()

                    embedding = blob_to_ndarray(item.embedding_blob)
                    result = self.recogniser.recognise(face_embedding=embedding)

                    # Prevent overwrite with previously rejected user
                    if result and result.person_id == item.rejected_person_id:
                        result = None

                    # Assign new recognised match to suggested ID
                    if result is not None:
                        item.suggested_person_id = result.person_id
                        item.best_similarity = result.similarity

                    if task_context:
                        task_context.report_progress(
                            completed=index,
                            total=total,
                            message=f"Checking face {index} of {total}",
                        )

                session.commit()
                return self.make_scan_response(pending)
            except Exception:
                session.rollback()
                self.logger.error("Failed to scan queued items: ", traceback.format_exc())
                raise

    def fetch_people(self, limit: int = 10, offset: int = 0) -> List[Person]:
        with self.database.get_session() as session:
            try:
                people = PeopleRepository.fetch(session=session, limit=limit, offset=offset)
                return [
                    Person(
                        id=person.id,
                        name=person.name,
                        count=len(person.references),
                        thumbnail=bytes_to_base64(person.references[0].thumbnail_blob)
                    )
                    for person in people
                ]
            except:
                raise Exception("Something went wrong. Error: {}".format(traceback.format_exc()))

    def purge_faces(self) -> bool:
        with self.database.get_session() as session:
            try:
                result1 = ReviewRepository.purge_faces(session=session)
                if not result1:
                    raise Exception("Something went wrong. Error: {}".format(traceback.format_exc()))
                result2 = FaceRepository.purge_faces(session=session)
                if not result2:
                    raise Exception("Something went wrong. Error: {}".format(traceback.format_exc()))
                result3 = PeopleRepository.purge_faces(session=session)
                if not result3:
                    raise Exception("Something went wrong. Error: {}".format(traceback.format_exc()))
                return True
            except Exception as err:
                self.logger.error(err)
                session.rollback()
                return False
            finally:
                session.commit()

    def close(self):
        self.database.close()