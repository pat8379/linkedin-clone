from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session

from app.access import connections_by_other
from app.db import get_db
from app.deps import get_current_user
from app.models import Connection, ConnectionStatus, User
from app.present import person_card
from app.schemas import PersonCard

router = APIRouter(tags=["people"])


def _pattern(query: str) -> str:
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


@router.get("/search/people", response_model=list[PersonCard])
def search_people(
    q: str = Query(default="", max_length=100),
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> list[PersonCard]:
    term = q.strip()
    if not term:
        return []
    pattern = _pattern(term)
    people = db.scalars(
        select(User)
        .where(
            User.id != viewer.id,
            or_(
                User.full_name.ilike(pattern, escape="\\"),
                User.headline.ilike(pattern, escape="\\"),
            ),
        )
        .order_by(User.full_name)
        .limit(20)
    ).all()
    states = connections_by_other(db, viewer.id, [person.id for person in people])
    return [person_card(person, states.get(person.id), viewer.id) for person in people]


@router.get("/people/suggestions", response_model=list[PersonCard])
def suggestions(
    limit: int = Query(default=8, ge=1, le=20),
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> list[PersonCard]:
    active = exists(
        select(Connection.id).where(
            Connection.status.in_([ConnectionStatus.pending.value, ConnectionStatus.accepted.value]),
            or_(
                and_(Connection.requester_id == viewer.id, Connection.addressee_id == User.id),
                and_(Connection.requester_id == User.id, Connection.addressee_id == viewer.id),
            ),
        )
    )
    people = db.scalars(
        select(User)
        .where(User.id != viewer.id, ~active)
        .order_by(func.lower(User.full_name))
        .limit(limit)
    ).all()
    states = connections_by_other(db, viewer.id, [person.id for person in people])
    return [person_card(person, states.get(person.id), viewer.id) for person in people]
