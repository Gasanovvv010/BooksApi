from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, EmailStr, field_validator

from models import Role


def _not_blank(value: str) -> str:
    """Strip the string and reject values made only of whitespace."""
    value = value.strip()
    if not value:
        raise ValueError("must not be empty or whitespace only")
    return value


class BookCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    pages: int = Field(ge=1)
    author_id: int

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        return _not_blank(v)

class BookUpdate(BaseModel):
    title: Optional[str] = Field(
        min_length=1,
        max_length=255,
        default=None)
    pages: Optional[int] = Field(ge=1, default=None)
    author_id: Optional[int] = None

    @field_validator("title", "pages", "author_id")
    @classmethod
    def not_null_if_sent(cls, v):
        # the field may be omitted, but an explicit null is not allowed
        # (all three columns are NOT NULL)
        if v is None:
            raise ValueError("must not be null")
        return v

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, v: str) -> str:
        return _not_blank(v)

class BookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    pages: int
    author_id: int

class AuthorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        return _not_blank(v)

class AuthorUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        return _not_blank(v)

class AuthorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    books: list[BookOut] = []


class UserRegister(BaseModel):
    email:EmailStr
    password: str = Field(min_length=6, max_length=128)
    role:Optional[Role] = Role.user

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    role: Role
    is_active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "Bearer"
