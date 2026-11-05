from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access import find_connection
from app.db import get_db
from app.deps import get_current_user
from app.models import Connection, ConnectionStatus, User
from app.present import person_brief
from app.schemas import (
    AcceptedConnections,
    ConnectionCreate,
    ConnectionPeer,
    PendingConnections,
)

router = APIRouter(prefix="/connections", tags=["connections"])


def _peer(db: Session, row: Connection, viewer_id: UUID) -> ConnectionPeer:
    other_id = row.addressee_id if row.requester_id == viewer_id else row.requester_id
    other = db.get(User, other_id)
    if other is None:
        raise HTTPException(status_code=404, detail="Person not found")
    return ConnectionPeer(
        id=row.id,
        status=row.status,
        created_at=row.created_at,
        user=person_brief(other),
    )


def _party(db: Session, connection_id: UUID, viewer_id: UUID) -> Connection:
    row = db.get(Connection, connection_id)
    if row is None or viewer_id not in (row.requester_id, row.addressee_id):
        raise HTTPException(status_code=404, detail="Connection not found")
    return row


@router.post("", response_model=ConnectionPeer, status_code=201)
def create_connection(
    payload: ConnectionCreate,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> ConnectionPeer:
    if payload.user_id == viewer.id:
        raise HTTPException(status_code=400, detail="You cannot connect with yourself")
    other = db.get(User, payload.user_id)
    if other is None:
        raise HTTPException(status_code=404, detail="Person not found")
    existing = find_connection(db, viewer.id, other.id)
    if existing is None:
        row = Connection(
            requester_id=viewer.id,
            addressee_id=other.id,
            status=ConnectionStatus.pending.value,
        )
        db.add(row)
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(status_code=409, detail="A connection already exists") from exc
        db.refresh(row)
        return _peer(db, row, viewer.id)
    if existing.status == ConnectionStatus.accepted.value:
        raise HTTPException(status_code=409, detail="You are already connected")
    if existing.status == ConnectionStatus.pending.value:
        raise HTTPException(status_code=409, detail="A request is already pending")
    existing.requester_id = viewer.id
    existing.addressee_id = other.id
    existing.status = ConnectionStatus.pending.value
    db.commit()
    db.refresh(existing)
    return _peer(db, existing, viewer.id)


@router.get("")
def list_connections(
    status: str = Query(pattern="^(pending|accepted)$"),
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> PendingConnections | AcceptedConnections:
    if status == "pending":
        incoming = db.scalars(
            select(Connection)
            .where(
                Connection.addressee_id == viewer.id,
                Connection.status == ConnectionStatus.pending.value,
            )
            .order_by(Connection.created_at.desc())
        ).all()
        outgoing = db.scalars(
            select(Connection)
            .where(
                Connection.requester_id == viewer.id,
                Connection.status == ConnectionStatus.pending.value,
            )
            .order_by(Connection.created_at.desc())
        ).all()
        return PendingConnections(
            incoming=[_peer(db, row, viewer.id) for row in incoming],
            outgoing=[_peer(db, row, viewer.id) for row in outgoing],
        )
    rows = db.scalars(
        select(Connection)
        .where(
            Connection.status == ConnectionStatus.accepted.value,
            (Connection.requester_id == viewer.id) | (Connection.addressee_id == viewer.id),
        )
        .order_by(Connection.created_at.desc())
    ).all()
    return AcceptedConnections(connections=[_peer(db, row, viewer.id) for row in rows])


@router.post("/{connection_id}/accept", response_model=ConnectionPeer)
def accept_connection(
    connection_id: UUID,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> ConnectionPeer:
    row = _party(db, connection_id, viewer.id)
    if row.addressee_id != viewer.id:
        raise HTTPException(status_code=403, detail="Only the recipient can accept this request")
    if row.status != ConnectionStatus.pending.value:
        raise HTTPException(status_code=409, detail="This request is no longer pending")
    row.status = ConnectionStatus.accepted.value
    db.commit()
    db.refresh(row)
    return _peer(db, row, viewer.id)


@router.post("/{connection_id}/decline", response_model=ConnectionPeer)
def decline_connection(
    connection_id: UUID,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> ConnectionPeer:
    row = _party(db, connection_id, viewer.id)
    if row.addressee_id != viewer.id:
        raise HTTPException(status_code=403, detail="Only the recipient can decline this request")
    if row.status != ConnectionStatus.pending.value:
        raise HTTPException(status_code=409, detail="This request is no longer pending")
    row.status = ConnectionStatus.declined.value
    db.commit()
    db.refresh(row)
    return _peer(db, row, viewer.id)


@router.delete("/{connection_id}", status_code=204)
def delete_connection(
    connection_id: UUID,
    db: Session = Depends(get_db),
    viewer: User = Depends(get_current_user),
) -> None:
    row = _party(db, connection_id, viewer.id)
    if row.status == ConnectionStatus.pending.value:
        if row.requester_id != viewer.id:
            raise HTTPException(status_code=403, detail="Only the sender can withdraw this request")
    elif row.status != ConnectionStatus.accepted.value:
        raise HTTPException(status_code=409, detail="This request was already declined")
    db.delete(row)
    db.commit()
