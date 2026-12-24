
from pathlib import Path

import numpy as np
from sqlalchemy import select

from schemas import DetectedFace
from .database.db import Database
from .database.models import KnownFacesModel, FaceReferenceModel


class PeopleService:
    def __init__(self, database: Database):
        self.database = database

    def register_reference_faces(
        self,
        name: str,
        faces: list[DetectedFace],
    ) -> int:
        name = name.strip()

        if not name:
            raise ValueError("Person name cannot be empty")

        if not faces:
            return 0

        with self.database.SessionLocal.begin() as session:
            person = session.scalar(
                select(KnownFacesModel).where(KnownFacesModel.name == name)
            )

            if person is None:
                person = KnownFacesModel(name=name)
                session.add(person)
                session.flush()

            for face in faces:
                reference = FaceReferenceModel(
                    person_id=person.id,
                    embedding_blob=face.embedding.astype(np.float32).tobytes()
                )

                session.add(reference)

        return len(faces)
