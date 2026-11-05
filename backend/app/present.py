from uuid import UUID

from app.models import Connection, User
from app.schemas import ConnectionState, PersonBrief, PersonCard


def person_brief(user: User) -> PersonBrief:
    return PersonBrief(id=user.id, full_name=user.full_name, headline=user.headline)


def connection_state(row: Connection | None, viewer_id: UUID) -> ConnectionState | None:
    if row is None:
        return None
    direction = "outgoing" if row.requester_id == viewer_id else "incoming"
    return ConnectionState(id=row.id, status=row.status, direction=direction)


def person_card(user: User, row: Connection | None, viewer_id: UUID) -> PersonCard:
    return PersonCard(
        id=user.id,
        full_name=user.full_name,
        headline=user.headline,
        location=user.location,
        connection=connection_state(row, viewer_id),
    )
