import logging
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import List

import numpy as np

from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from core.database import ReviewQueueModel


class ReviewRepository:

    @staticmethod
    def create(
            session: Session,
            *,
            job_id: str,
            frame_hash: str,
            box_hash: str,
            bbox: tuple[float, float, float, float],
            embedding: np.ndarray,
            person_id: int | None = None,
            best_similarity: float | None = None,
            thumbnail: bytes | None = None,
            source_path: str | Path | None = None,
    ) -> ReviewQueueModel:

        review = ReviewQueueModel(
            job_id=job_id,
            frame_hash=frame_hash,
            box_hash=box_hash,
            embedding_blob=np.asarray(embedding, dtype=np.float32).tobytes(),
            thumbnail_blob=thumbnail,
            suggested_person_id=person_id,
            best_similarity=best_similarity,
            source_path=str(source_path)
        )

        review.set_bbox(*bbox)

        session.add(review)
        session.flush()

        return review

    @staticmethod
    def get(
            session: Session,
            review_id: int
    ) -> ReviewQueueModel | None:
        return session.get(ReviewQueueModel, review_id)

    @staticmethod
    def list_pending(
            session: Session,
            limit: int = 50,
            offset: int = 0
    ) -> list[ReviewQueueModel]:

        statement = (
            select(ReviewQueueModel)
            .where(
                ReviewQueueModel.is_reviewed.is_(False),
                ReviewQueueModel.is_ignored.is_(False),
            )
            .order_by(ReviewQueueModel.id)
            .limit(limit)
            .offset(offset)
        )

        return list(session.scalars(statement).all())

    @staticmethod
    def list_pending_all(session: Session) -> List[ReviewQueueModel]:
        """Fetch all review items that have not been reviewed and do not have a suggested match already"""
        return list(session.scalars(
            select(ReviewQueueModel)
            .where(
                ReviewQueueModel.is_reviewed.is_(False),
                ReviewQueueModel.is_ignored.is_(False),
                ReviewQueueModel.suggested_person_id.is_(None)
            )
            .order_by(ReviewQueueModel.id)
        ).all())

    def mark_reviewed(
        self,
        session: Session,
        review_id: int,
    ) -> bool:

        review = self.get(session, review_id)

        if review is None:
            return False

        review.is_reviewed = True
        review.reviewed_at = datetime.now(timezone.utc)

        return True

    def ignore(
        self,
        session: Session,
        review_id: int,
    ) -> bool:

        review = self.get(session, review_id)

        if review is None:
            return False

        review.is_ignored = True
        review.reviewed_at = datetime.now(timezone.utc)

        return True

    def reject_suggestion(
        self,
        session: Session,
        review_id: int,
    ) -> bool:

        review = self.get(session, review_id)

        if review is None or review.person_id is None:
            return False

        review.rejected_person_id = review.person_id
        review.suggested_person_id = None
        review.best_similarity = None

        return True

    @staticmethod
    def get_by_job_id(session: Session, job_id: str) -> List[ReviewQueueModel]:
        statement = (
            select(ReviewQueueModel)
            .where(
                ReviewQueueModel.job_id == job_id
            )
            .order_by(ReviewQueueModel.id)
        )

        return list(session.scalars(statement).all())

    @staticmethod
    def purge_faces(session: Session) -> bool:
        try:
            session.execute(delete(ReviewQueueModel))
            return True
        except Exception: # noqa
            logging.getLogger(__name__).error(traceback.format_exc())
            return False