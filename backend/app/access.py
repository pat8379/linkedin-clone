from uuid import UUID

from fastapi import Depends, Header, HTTPException
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.auth import decode_token
from app.db import get_db
from app.models import Connection, ConnectionStatus, Post, User


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization.split(" ", 1)[1].strip()
    try:
        user_id = decode_token(token)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Not authenticated") from exc
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


def find_connection(db: Session, left: UUID, right: UUID) -> Connection | None:
    return db.scalar(
        select(Connection).where(
            or_(
                and_(Connection.requester_id == left, Connection.addressee_id == right),
                and_(Connection.requester_id == right, Connection.addressee_id == left),
            )
        )
    )


def can_see_post(db: Session, viewer: User, post: Post) -> bool:
    if post.author_id == viewer.id:
        return True
    row = find_connection(db, viewer.id, post.author_id)
    return row is not None and row.status == ConnectionStatus.accepted.value


def get_visible_post(db: Session, viewer: User, post_id: UUID) -> Post:
    post = db.get(Post, post_id)
    if post is None or not can_see_post(db, viewer, post):
        raise HTTPException(status_code=404, detail="Post not found")
    return post


def accepted_peer_ids(db: Session, user_id: UUID) -> set[UUID]:
    rows = db.scalars(
        select(Connection).where(
            Connection.status == ConnectionStatus.accepted.value,
            or_(Connection.requester_id == user_id, Connection.addressee_id == user_id),
        )
    ).all()
    peers: set[UUID] = set()
    for row in rows:
        peers.add(row.addressee_id if row.requester_id == user_id else row.requester_id)
    return peers


def connections_by_other(db: Session, viewer_id: UUID, user_ids: list[UUID]) -> dict[UUID, Connection]:
    if not user_ids:
        return {}
    rows = db.scalars(
        select(Connection).where(
            or_(
                and_(Connection.requester_id == viewer_id, Connection.addressee_id.in_(user_ids)),
                and_(Connection.addressee_id == viewer_id, Connection.requester_id.in_(user_ids)),
            )
        )
    ).all()
    mapped: dict[UUID, Connection] = {}
    for row in rows:
        other = row.addressee_id if row.requester_id == viewer_id else row.requester_id
        mapped[other] = row
    return mapped


def next_position(db: Session, model, user_id: UUID) -> int:
    current = db.scalar(select(func.max(model.position)).where(model.user_id == user_id))
    return 0 if current is None else current + 1
