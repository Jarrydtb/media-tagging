import numpy as np
from sqlalchemy import select

from common.schema import PersonMatch
from core.database import Database, FaceReferenceModel, KnownFacesModel

class FaceRecogniser:

    def __init__(self, database: Database):
        self.database = database
        self.threshold: float = 0.5

    def _fetch_reference_embeddings(self):
        references = []
        with self.database.get_session() as session:
            statement = (
                select(
                    KnownFacesModel.id,
                    KnownFacesModel.name,
                    FaceReferenceModel.embedding_blob
                )
                .join(
                    FaceReferenceModel,
                    FaceReferenceModel.person_id == KnownFacesModel.id
                )
            )

            rows = session.execute(statement).all()
            for person_id, name, embedding_blob in rows:
                embedding = np.frombuffer(
                    embedding_blob,
                    dtype=np.float32,
                )
                references.append((person_id, name, embedding))
        return references

    def recognise(self, face_embedding: np.ndarray) -> PersonMatch|None:
        references = self._fetch_reference_embeddings()

        if not references:
            return None

        best_match: None | PersonMatch = None

        for person_id, name, reference_embedding in references:

            if reference_embedding.shape != face_embedding.shape:
                continue

            similarity = float(
                np.dot(face_embedding, reference_embedding)
            )

            if best_match is None or similarity > best_match.similarity:
                best_match = PersonMatch(person_id=person_id, name=name, similarity=similarity)

            if best_match is None:
                continue

            if best_match.similarity < self.threshold:
                continue

            return best_match
        return None