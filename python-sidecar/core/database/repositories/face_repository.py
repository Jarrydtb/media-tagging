import logging
import traceback

import numpy as np
from sqlalchemy import delete
from sqlalchemy.orm import Session

from core.database import FaceReferenceModel


class FaceRepository:

    @staticmethod
    def create(session: Session, person_id: int, embedding: np.ndarray | bytes, thumbnail: bytes) -> FaceReferenceModel:
        em_blob = embedding
        if isinstance(em_blob, np.ndarray):
            em_blob = np.asarray(embedding, dtype=np.float32).tobytes()

        face = FaceReferenceModel(
            person_id=person_id,
            embedding_blob=em_blob,
            thumbnail_blob=thumbnail
        )

        session.add(face)
        session.flush()
        return face


    @staticmethod
    def purge_faces(session: Session) -> bool:
        try:
            session.execute(delete(FaceReferenceModel))
            return True
        except Exception: # noqa
            logging.getLogger(__name__).error(traceback.format_exc())
            return False