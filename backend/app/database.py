"""
Database engine / session setup for TaskFlow.

Uses SQLite for zero-config local development. get_db() is the shared
FastAPI dependency (Task 6, Section 1) that every endpoint reuses instead
of each endpoint opening its own session.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQLALCHEMY_DATABASE_URL = "sqlite:///./taskflow.db"

# check_same_thread=False is needed only for SQLite when used with FastAPI's
# threaded request handling.
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    Shared DB-session dependency (Section 1, Task 6).

    Reused via Depends(get_db) across every router in this project --
    CRUD endpoints (Section 1), the sort/search endpoints (Section 2),
    and the quick-add endpoint (Section 3) all pull from this same
    function, so the session-management logic is written exactly once.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
