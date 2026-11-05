import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class OrmModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserPrivate(OrmModel):
    id: uuid.UUID
    email: EmailStr
    full_name: str
    headline: str
    about: str
    location: str


class AuthResponse(BaseModel):
    token: str
    user: UserPrivate


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: str = Field(min_length=1, max_length=120)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("full_name")
    @classmethod
    def _name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Name is required")
        return cleaned


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        return value.strip().lower()


class ProfilePatch(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    headline: str | None = Field(default=None, max_length=220)
    about: str | None = Field(default=None, max_length=5000)
    location: str | None = Field(default=None, max_length=120)

    @field_validator("full_name", "headline", "location")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("about")
    @classmethod
    def _about(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator("full_name")
    @classmethod
    def _name(cls, value: str | None) -> str | None:
        if value is not None and not value:
            raise ValueError("Name is required")
        return value


class ExperienceIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    company: str = Field(min_length=1, max_length=160)
    start_date: date
    end_date: date | None = None
    description: str = Field(default="", max_length=4000)
    position: int | None = Field(default=None, ge=0)

    @field_validator("title", "company", "description")
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def _dates(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        if not self.title or not self.company:
            raise ValueError("Title and company are required")
        return self


class ExperiencePatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    company: str | None = Field(default=None, min_length=1, max_length=160)
    start_date: date | None = None
    end_date: date | None = None
    description: str | None = Field(default=None, max_length=4000)
    position: int | None = Field(default=None, ge=0)
    clear_end_date: bool = False

    @field_validator("title", "company", "description")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()


class ExperienceOut(OrmModel):
    id: uuid.UUID
    title: str
    company: str
    start_date: date
    end_date: date | None
    description: str
    position: int


class EducationIn(BaseModel):
    school: str = Field(min_length=1, max_length=160)
    degree: str = Field(default="", max_length=160)
    field_of_study: str = Field(default="", max_length=160)
    start_year: int | None = Field(default=None, ge=1900, le=2100)
    end_year: int | None = Field(default=None, ge=1900, le=2100)
    position: int | None = Field(default=None, ge=0)

    @field_validator("school", "degree", "field_of_study")
    @classmethod
    def _strip(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def _years(self):
        if not self.school:
            raise ValueError("School is required")
        if self.start_year and self.end_year and self.end_year < self.start_year:
            raise ValueError("end_year must be on or after start_year")
        return self


class EducationPatch(BaseModel):
    school: str | None = Field(default=None, min_length=1, max_length=160)
    degree: str | None = Field(default=None, max_length=160)
    field_of_study: str | None = Field(default=None, max_length=160)
    start_year: int | None = Field(default=None, ge=1900, le=2100)
    end_year: int | None = Field(default=None, ge=1900, le=2100)
    position: int | None = Field(default=None, ge=0)
    clear_end_year: bool = False

    @field_validator("school", "degree", "field_of_study")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()


class EducationOut(OrmModel):
    id: uuid.UUID
    school: str
    degree: str
    field_of_study: str
    start_year: int | None
    end_year: int | None
    position: int


class SkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def _strip(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Skill name is required")
        return cleaned


class SkillOut(OrmModel):
    id: uuid.UUID
    name: str


class ConnectionState(BaseModel):
    id: uuid.UUID
    status: Literal["pending", "accepted", "declined"]
    direction: Literal["incoming", "outgoing"]


class ProfileOut(BaseModel):
    id: uuid.UUID
    full_name: str
    headline: str
    about: str
    location: str
    connection_count: int
    connection: ConnectionState | None
    experiences: list[ExperienceOut]
    educations: list[EducationOut]
    skills: list[SkillOut]


class PersonBrief(BaseModel):
    id: uuid.UUID
    full_name: str
    headline: str


class PersonCard(PersonBrief):
    location: str
    connection: ConnectionState | None


class PostIn(BaseModel):
    body: str = Field(min_length=1, max_length=3000)

    @field_validator("body")
    @classmethod
    def _strip(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Post cannot be empty")
        return cleaned


class PostOut(BaseModel):
    id: uuid.UUID
    body: str
    created_at: datetime
    author: PersonBrief
    like_count: int
    liked_by_me: bool
    comment_count: int


class FeedOut(BaseModel):
    items: list[PostOut]


class LikeOut(BaseModel):
    like_count: int
    liked_by_me: bool


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=1000)

    @field_validator("body")
    @classmethod
    def _strip(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Comment cannot be empty")
        return cleaned


class CommentOut(BaseModel):
    id: uuid.UUID
    body: str
    created_at: datetime
    author: PersonBrief


class ConnectionCreate(BaseModel):
    user_id: uuid.UUID


class ConnectionPeer(BaseModel):
    id: uuid.UUID
    status: Literal["pending", "accepted", "declined"]
    created_at: datetime
    user: PersonBrief


class PendingConnections(BaseModel):
    incoming: list[ConnectionPeer]
    outgoing: list[ConnectionPeer]


class AcceptedConnections(BaseModel):
    connections: list[ConnectionPeer]
