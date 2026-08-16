"""
SQLAlchemy ORM models for TaskFlow (Section 1, Task 1 & 2).

Three related tables:
    users (1) --- (many) projects (1) --- (many) tasks

- projects.owner_id -> users.id (FK)
- tasks.project_id  -> projects.id (FK)
- users.email is UNIQUE and NOT NULL
- tasks.title is NOT NULL
- tasks.priority is restricted to "low" / "medium" / "high" at the
  Pydantic layer (schemas.py) -- the same closed set Section 3's AI
  parser produces.
- tasks.due_date is deliberately a plain text column (not a Date/DateTime
  type) because it must hold either a real manually-entered date OR a raw
  AI-parsed phrase like "next friday".
"""
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)

    # One user -> many projects
    projects = relationship(
        "Project", back_populates="owner", cascade="all, delete-orphan"
    )


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner = relationship("User", back_populates="projects")
    # One project -> many tasks
    tasks = relationship(
        "Task", back_populates="project", cascade="all, delete-orphan"
    )


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    status = Column(String, nullable=False, default="todo")  # todo/in_progress/done
    priority = Column(String, nullable=False, default="medium")  # low/medium/high
    due_date = Column(String, nullable=True)  # plain text -- see module docstring
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)

    project = relationship("Project", back_populates="tasks")
