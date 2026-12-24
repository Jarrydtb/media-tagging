import logging
import typing
import uuid
from pathlib import Path
from typing import List

from core import Service
from common.pathutils import count_media_files, iter_media_files
from common.schema import PersonSearchResult, FaceAnalysisResult, Person, ScanJobResult
from application.task_manager import TaskContext, TaskManager


class Application:

    def __init__(self, database_path: Path, event_callback: typing.Callable = None, workers: int = 2):
        self.logger = logging.getLogger(__name__)
        self.service = Service(
            database_path=database_path,
        )

        self.task_manager = TaskManager(
            max_workers=workers,
            event_callback=event_callback,
        )

    def scan(self, paths: list[Path]) -> dict:
        job_id = str(uuid.uuid4())
        def operation(context: TaskContext):
            total = count_media_files(paths)
            results = []

            for progress, image_path in enumerate(iter_media_files(paths), start=1):
                self.logger.info("Recognising face %d in %s", progress, image_path.name)

                context.raise_if_cancelled()

                result = self.service.scan([image_path], job_id)

                if result:
                    results.extend(result)

                self.logger.info("Recognition finished for face %d", progress)

                context.report_progress(progress, total, message=f"Scanning {image_path.name}")

            return results
        task_id = self.task_manager.submit(operation)
        return {"task_id": task_id, "job_id": job_id}

    def fetch_scan_result(self, job_id: str) -> ScanJobResult:
        return self.service.fetch_scan_result(job_id)

    def search_people(self, name: str, limit: int = 20) -> List[PersonSearchResult]:
        return self.service.search_people(name, limit)

    def create_person_from_face(self, name: str, review_id: int) -> PersonSearchResult:
        if name is None:
            raise ValueError("Name is invalid")

        if review_id is None:
            raise ValueError("Review ID is invalid")

        return self.service.create_person_from_face(name=name, review_id=review_id)

    def accept_match(self, review_id: int) -> bool:
        """Approve match given in review model"""
        return self.service.accept_match(review_id)

    def assign_person(self, review_id: int, person_id) -> bool:
        """Assign person to review item"""
        return self.service.assign_person(review_id, person_id)

    def fetch_queue(self, limit: int, offset: int) -> List[FaceAnalysisResult]:
        """Fetch all queued items that have not been reviewed"""
        return self.service.fetch_queue(limit, offset)

    def queue_rescan(self) -> dict:
        """Rescan all queued items"""
        def task(context: TaskContext):
            self.service.queue_rescan(context)
        task_id = self.task_manager.submit(task)
        return {"task_id": task_id, "job_id": None}

    def fetch_people(self, limit: int, offset: int) -> List[Person]:
        return self.service.fetch_people(limit, offset)

    def get_task(self, task_id: str):
        return self.task_manager.get_task(task_id)

    def cancel_task(self, task_id: str) -> bool:
        return self.task_manager.cancel(task_id)

    def purge_faces(self) -> bool:
        return self.service.purge_faces()

    def shutdown(self):
        self.task_manager.shutdown()
        self.service.close()
