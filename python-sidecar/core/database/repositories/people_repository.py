import logging
import traceback
from typing import List

from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from common.schema import PersonSearchResult
from core.database import KnownFacesModel


class PeopleRepository:

    @staticmethod
    def create(session: Session, name: str):
        person = KnownFacesModel(name=name)
        session.add(person)
        session.flush()
        return person

    @staticmethod
    def get(session: Session, person_id: int) -> KnownFacesModel | None:
        return session.query(KnownFacesModel).filter_by(id=person_id).first()

    @staticmethod
    def get_by_name(session: Session, name: str) -> KnownFacesModel | None:
        return session.query(KnownFacesModel).filter_by(name=name).first()

    @staticmethod
    def fetch(session: Session, limit: int, offset: int) -> List[KnownFacesModel]:
        statement = (
            select(KnownFacesModel)
            .offset(offset)
            .limit(limit)
        )
        return list(session.scalars(statement).all())

    @staticmethod
    def purge_faces(session: Session) -> bool:
        try:
            session.execute(delete(KnownFacesModel))
            return True
        except Exception: # noqa
            logging.getLogger(__name__).error(traceback.format_exc())
            return False

    @staticmethod
    def search_people(session: Session, name: str, limit: int = 20) -> list[PersonSearchResult]:
        if not name.strip():
            return []
        statement = (
            select(KnownFacesModel)
            .where(KnownFacesModel.name.ilike(f"%{name.strip()}%"))
            .order_by(KnownFacesModel.name)
            .limit(limit)
        )
        people = session.scalars(statement).all()
        return [PersonSearchResult(id=person.id, name=person.name) for person in people]