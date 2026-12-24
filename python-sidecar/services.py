from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class JobState:
    job_id: str
    status: str  # "running" | "cancelling" | "completed" | "cancelled" | "failed"
    files_processed: int = 0
    detections_found: int = 0


class FaceSidecarService:
    
    def __init__(self, repo: Any, vision: Any, jobs: Any) -> None:
        self.repo = repo          # ReviewRepository
        self.vision = vision      # VisionEngine
        self.jobs = jobs          # JobManager (threads, cancel events, notifications)
        self._gallery_cache: dict[str, Any] = {}

    def analyse_start(self, params: dict[str, Any]) -> dict[str, Any]:
        # Validate paths/model_version, spawn background worker via self.jobs
        ...

    def analyse_cancel(self, params: dict[str, Any]) -> dict[str, Any]:
        # Signal cancel_event on self.jobs[params["job_id"]]
        ...

    def analyse_status(self, params: dict[str, Any]) -> dict[str, Any]:
        # Read snapshot from self.jobs
        ...

    def review_list(self, params: dict[str, Any]) -> dict[str, Any]:
        # Query repo for pending Found + Unknown rows, serialize thumbnails as base64
        ...

    def review_accept(self, params: dict[str, Any]) -> dict[str, Any]:
        # repo.accept_review(review_id) -> invalidate self._gallery_cache[model_version]
        ...

    def review_reject(self, params: dict[str, Any]) -> dict[str, Any]:
        # repo.reject_review(review_id) -> moves person_id to rejected_person_id
        ...

    def review_assign(self, params: dict[str, Any]) -> dict[str, Any]:
        # repo.assign_review(review_id, person_id) -> invalidate gallery cache
        ...

    def review_create_and_assign(self, params: dict[str, Any]) -> dict[str, Any]:
        # repo.create_and_assign_review(review_id, name) -> invalidate gallery cache
        ...

    def review_dismiss(self, params: dict[str, Any]) -> dict[str, Any]:
        # repo.dismiss_review(review_id)
        ...

    def faces_list(self, params: dict[str, Any]) -> dict[str, Any]:
        # repo.list_known_faces_with_ref_counts()
        ...

    def maintenance_purge_thumbnails(self, params: dict[str, Any]) -> dict[str, Any]:
        # repo.clear_reviewed_or_ignored_thumbnails()
        ...