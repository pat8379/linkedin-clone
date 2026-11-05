from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import create_token, hash_password, verify_password
from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import AuthResponse, LoginIn, RegisterIn, UserPrivate
from app.seed import MAYA_EMAIL

router = APIRouter(prefix="/auth", tags=["auth"])


def _auth(user: User) -> AuthResponse:
    return AuthResponse(token=create_token(user.id), user=UserPrivate.model_validate(user))


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)) -> AuthResponse:
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(status_code=409, detail="An account with that email already exists")
    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _auth(user)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginIn, db: Session = Depends(get_db)) -> AuthResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return _auth(user)


@router.post("/demo", response_model=AuthResponse)
def demo(db: Session = Depends(get_db)) -> AuthResponse:
    user = db.scalar(select(User).where(User.email == MAYA_EMAIL))
    if user is None:
        raise HTTPException(status_code=404, detail="Sample account is not available")
    return _auth(user)


@router.get("/me", response_model=UserPrivate)
def me(user: User = Depends(get_current_user)) -> User:
    return user
