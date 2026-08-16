"""
Pydantic request/response models (Section 1, Task 3).

- priority uses Literal["low", "medium", "high"] -- the Field constraint.
- TaskCreate has a custom validator that rejects a blank title after
  trimming whitespace.
"""
from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


# ---------- User ----------
class UserCreate(BaseModel):
    name: str
    email: EmailStr


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr

    model_config = {"from_attributes": True}


# ---------- Project ----------
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    owner_id: int


class ProjectOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    owner_id: int

    model_config = {"from_attributes": True}


# ---------- Task ----------
class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    status: str = "todo"
    priority: Literal["low", "medium", "high"] = Field(
        default="medium",
        description="Closed set: low / medium / high (same set the AI parser produces).",
    )
    due_date: Optional[str] = None
    project_id: int

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, v: str) -> str:
        trimmed = v.strip()
        if not trimmed:
            raise ValueError("title must not be blank")
        return trimmed


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[Literal["low", "medium", "high"]] = None
    due_date: Optional[str] = None

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        trimmed = v.strip()
        if not trimmed:
            raise ValueError("title must not be blank")
        return trimmed


class TaskOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    status: str
    priority: Literal["low", "medium", "high"]
    due_date: Optional[str] = None
    project_id: int

    model_config = {"from_attributes": True}


# ---------- Quick-add (Section 3) ----------
class QuickAddRequest(BaseModel):
    description: str
    project_id: int

    @field_validator("description")
    @classmethod
    def description_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("description must not be blank")
        return v
