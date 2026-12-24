from sqlalchemy import select
from sqlalchemy.orm import Session

from common.schema import PersonSearchResult
from core.database import KnownFacesModel


def search_people(
    session: Session,
    name: str,
    limit: int = 20,
) -> list[PersonSearchResult]:

    if not name.strip():
        return []

    statement = (
        select(KnownFacesModel)
        .where(KnownFacesModel.name.ilike(f"%{name.strip()}%"))
        .order_by(KnownFacesModel.name)
        .limit(limit)
    )

    people = session.scalars(statement).all()

    return [
        PersonSearchResult(id=person.id, name=person.name)
        for person in people
    ]