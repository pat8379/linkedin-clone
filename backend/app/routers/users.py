from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.access import find_connection, next_position
from app.deps import get_current_user
from app.db import get_db
from app.models import Connection, ConnectionStatus, Education, Experience, Skill, User
from app.present import connection_state
from app.schemas import (
    EducationIn,
    EducationOut,
    EducationPatch,
    ExperienceIn,
    ExperienceOut,
    ExperiencePatch,
    ProfileOut,
    ProfilePatch,
    SkillIn,
    SkillOut,
)

router = APIRouter(tags=["users"])


def _profile(db: Session, user: User, viewer: User) -> ProfileOut:
    experiences = db.scalars(
        select(Experience)
        .where(Experience.user_id == user.id)
        .order_by(Experience.position, Experience.start_date.desc())
    ).all()
    educations = db.scalars(
        select(Education)
        .where(Education.user_id == user.id)
        .order_by(Education.position, Education.end_year.desc())
    ).all()
    skills = db.scalars(
        select(Skill).where(Skill.user_id == user.id).order_by(func.lower(Skill.name))
    ).all()
    connection_count = db.scalar(
        select(func.count())
        .select_from(Connection)
        .where(
            Connection.status == ConnectionStatus.accepted.value,
            or_(Connection.requester_id == user.id, Connection.addressee_id == user.id),
        )
    )
    state = None
    if viewer.id != user.id:
        state = connection_state(find_connection(db, viewer.id, user.id), viewer.id)
    return ProfileOut(
        id=user.id,
        full_name=user.full_name,
        headline=user.headline,
        about=user.about,
        location=user.location,
        connection_count=connection_count or 0,
        connection=state,
        experiences=[ExperienceOut.model_validate(item) for item in experiences],
        educations=[EducationOut.model_validate(item) for item in educations],
        skills=[SkillOut.model_validate(item) for item in skills],
    )


def _owned(db: Session, model, item_id, user_id, label: str):
    item = db.get(model, item_id)
    if item is None or item.user_id != user_id:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return item


@router.get("/users/{user_id}", response_model=ProfileOut)
def get_user(
    user_id: UUID, db: Session = Depends(get_db), viewer: User = Depends(get_current_user)
) -> ProfileOut:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Person not found")
    return _profile(db, user, viewer)


@router.patch("/users/me", response_model=ProfileOut)
def update_me(
    payload: ProfilePatch,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
) -> ProfileOut:
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(me, key, value)
    db.commit()
    db.refresh(me)
    return _profile(db, me, me)


@router.post("/users/me/experiences", response_model=ExperienceOut, status_code=201)
def create_experience(
    payload: ExperienceIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
) -> Experience:
    item = Experience(
        user_id=me.id,
        title=payload.title,
        company=payload.company,
        start_date=payload.start_date,
        end_date=payload.end_date,
        description=payload.description,
        position=payload.position if payload.position is not None else next_position(db, Experience, me.id),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/users/me/experiences/{experience_id}", response_model=ExperienceOut)
def update_experience(
    experience_id: UUID,
    payload: ExperiencePatch,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
) -> Experience:
    item = _owned(db, Experience, experience_id, me.id, "Experience")
    data = payload.model_dump(exclude_unset=True)
    clear_end = data.pop("clear_end_date", False)
    for key, value in data.items():
        setattr(item, key, value)
    if clear_end:
        item.end_date = None
    if item.end_date and item.end_date < item.start_date:
        raise HTTPException(status_code=422, detail="end_date must be on or after start_date")
    db.commit()
    db.refresh(item)
    return item


@router.delete("/users/me/experiences/{experience_id}", status_code=204)
def delete_experience(
    experience_id: UUID,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
) -> None:
    item = _owned(db, Experience, experience_id, me.id, "Experience")
    db.delete(item)
    db.commit()


@router.post("/users/me/educations", response_model=EducationOut, status_code=201)
def create_education(
    payload: EducationIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
) -> Education:
    item = Education(
        user_id=me.id,
        school=payload.school,
        degree=payload.degree,
        field_of_study=payload.field_of_study,
        start_year=payload.start_year,
        end_year=payload.end_year,
        position=payload.position if payload.position is not None else next_position(db, Education, me.id),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/users/me/educations/{education_id}", response_model=EducationOut)
def update_education(
    education_id: UUID,
    payload: EducationPatch,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
) -> Education:
    item = _owned(db, Education, education_id, me.id, "Education")
    data = payload.model_dump(exclude_unset=True)
    clear_end = data.pop("clear_end_year", False)
    for key, value in data.items():
        setattr(item, key, value)
    if clear_end:
        item.end_year = None
    if item.start_year and item.end_year and item.end_year < item.start_year:
        raise HTTPException(status_code=422, detail="end_year must be on or after start_year")
    db.commit()
    db.refresh(item)
    return item


@router.delete("/users/me/educations/{education_id}", status_code=204)
def delete_education(
    education_id: UUID,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
) -> None:
    item = _owned(db, Education, education_id, me.id, "Education")
    db.delete(item)
    db.commit()


@router.post("/users/me/skills", response_model=SkillOut, status_code=201)
def create_skill(
    payload: SkillIn,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
) -> Skill:
    existing = db.scalar(
        select(Skill).where(Skill.user_id == me.id, func.lower(Skill.name) == payload.name.lower())
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="You already added this skill")
    item = Skill(user_id=me.id, name=payload.name)
    db.add(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="You already added this skill") from exc
    db.refresh(item)
    return item


@router.delete("/users/me/skills/{skill_id}", status_code=204)
def delete_skill(
    skill_id: UUID,
    db: Session = Depends(get_db),
    me: User = Depends(get_current_user),
) -> None:
    item = _owned(db, Skill, skill_id, me.id, "Skill")
    db.delete(item)
    db.commit()
