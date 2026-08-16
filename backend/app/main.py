"""
TaskFlow backend -- one FastAPI service covering all three graded sections:
    Section 1: relational CRUD + stats + dependency + middleware + CORS
    Section 2: sort/search endpoints powered by the algorithms engine
    Section 3: AI quick-add endpoint powered by the mock parser

Run with:  uvicorn app.main:app --reload
"""
import time
import logging
from typing import List, Optional

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import func

from . import models, schemas
from .database import engine, get_db
from .algorithms import insertion_sort, binary_search, linear_search
from .ai_parser import mock_parse_task

# Create tables on startup (fine for this project's scope; a migration
# tool like Alembic would replace this in a production system).
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="TaskFlow API")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("taskflow")

# ---------------------------------------------------------------------------
# Section 1, Task 8: CORS -- explicit origin, explicit methods/headers.
# Change this origin to match wherever you actually serve frontend/ from.
# ---------------------------------------------------------------------------
FRONTEND_ORIGIN = "http://127.0.0.1:5500"

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN, "http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


# ---------------------------------------------------------------------------
# Section 1, Task 7: custom middleware -- logs method, path, duration (ms)
# ---------------------------------------------------------------------------
@app.middleware("http")
async def log_requests(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(f"{request.method} {request.url.path} - {duration_ms:.2f}ms")
    return response


# ===========================================================================
# Section 1 -- Users
# ===========================================================================
@app.post("/users", response_model=schemas.UserOut, status_code=201)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == user.email).first()
    if existing:
        raise HTTPException(status_code=422, detail="Email already registered")
    db_user = models.User(name=user.name, email=user.email)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@app.get("/users", response_model=List[schemas.UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.query(models.User).all()


# ===========================================================================
# Section 1 -- Projects
# ===========================================================================
@app.post("/projects", response_model=schemas.ProjectOut, status_code=201)
def create_project(project: schemas.ProjectCreate, db: Session = Depends(get_db)):
    owner = db.query(models.User).filter(models.User.id == project.owner_id).first()
    if not owner:
        raise HTTPException(status_code=404, detail="Owner (user) not found")
    db_project = models.Project(
        name=project.name, description=project.description, owner_id=project.owner_id
    )
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project


@app.get("/projects", response_model=List[schemas.ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(models.Project).all()


# ===========================================================================
# Section 1 -- Tasks: full CRUD
# ===========================================================================
@app.post("/tasks", response_model=schemas.TaskOut, status_code=201)
def create_task(task: schemas.TaskCreate, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == task.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db_task = models.Task(**task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@app.get("/tasks", response_model=List[schemas.TaskOut])
def list_tasks(
    sort: Optional[str] = Query(default=None, description="priority | due_date"),
    db: Session = Depends(get_db),
):
    """
    Section 2, Task 4: when `sort` is given, ordering is produced by our
    OWN insertion_sort -- never the database's ORDER BY, never Python's
    built-in sorted()/list.sort().
    """
    db_tasks = db.query(models.Task).all()
    records = [
        {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "status": t.status,
            "priority": t.priority,
            "due_date": t.due_date,
            "project_id": t.project_id,
        }
        for t in db_tasks
    ]

    if sort == "priority":
        rank = {"low": 1, "medium": 2, "high": 3}
        for r in records:
            r["_priority_rank"] = rank.get(r["priority"], 2)
        insertion_sort(records, "_priority_rank")
        for r in records:
            del r["_priority_rank"]
    elif sort == "due_date":
        insertion_sort(records, "due_date")

    return records


@app.get("/tasks/search")
def search_tasks(
    title: str,
    algo: str = Query(default="binary", pattern="^(binary|linear)$"),
    db: Session = Depends(get_db),
):
    """
    Section 2, Task 4: builds an in-memory {"id", "title"} index from the
    real tasks table, then locates the exact-title match with our own
    binary_search (after sorting the index with insertion_sort) or
    linear_search over the unsorted index.
    """
    db_tasks = db.query(models.Task).all()
    index = [{"id": t.id, "title": t.title} for t in db_tasks]

    if algo == "binary":
        insertion_sort(index, "title")
        found_idx = binary_search(index, title, "title")
    else:
        found_idx = linear_search(index, title, "title")

    if found_idx == -1:
        raise HTTPException(status_code=404, detail="No task with that exact title")

    task_id = index[found_idx]["id"]
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    return schemas.TaskOut.model_validate(task)


@app.get("/tasks/{task_id}", response_model=schemas.TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.put("/tasks/{task_id}", response_model=schemas.TaskOut)
def update_task(task_id: int, task_update: schemas.TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    for field, value in task_update.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=200)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"detail": "Task deleted"}


# ===========================================================================
# Section 1, Task 5: per-project statistics -- aggregate in SQL, not Python
# ===========================================================================
@app.get("/projects/{project_id}/stats")
def project_stats(project_id: int, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    total = (
        db.query(func.count(models.Task.id))
        .filter(models.Task.project_id == project_id)
        .scalar()
    )
    by_status_rows = (
        db.query(models.Task.status, func.count(models.Task.id))
        .join(models.Project, models.Task.project_id == models.Project.id)
        .filter(models.Project.id == project_id)
        .group_by(models.Task.status)
        .all()
    )
    return {
        "project_id": project_id,
        "task_count": total or 0,
        "by_status": {status: count for status, count in by_status_rows},
    }


# ===========================================================================
# Section 3 -- AI Quick-Add
# ===========================================================================
def build_quickadd_prompt(description: str) -> dict:
    """
    Task 2: role-based message structure. This is what would be sent to
    a real LLM if USE_REAL_LLM were on; the mock parser below produces
    an equivalent result with zero network calls.
    """
    system_message = (
        "You are a task-parsing assistant. Given a free-text task description, "
        "extract a concise title, a priority (low/medium/high), and an optional "
        "due-date hint phrase. Respond only with structured fields."
    )
    user_message = description
    return {
        "messages": [
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_message},
        ]
    }


@app.post("/tasks/quick-add", response_model=schemas.TaskOut, status_code=201)
def quick_add_task(payload: schemas.QuickAddRequest, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=422, detail="project_id does not reference an existing project")

    # Build the role-based prompt (used by the optional real-LLM path;
    # the required mock below is what actually runs by default).
    _prompt = build_quickadd_prompt(payload.description)

    parsed = mock_parse_task(payload.description)

    # Validate against the Task response model BEFORE writing to the DB.
    try:
        candidate = schemas.TaskCreate(
            title=parsed["title"],
            priority=parsed["priority"],
            due_date=parsed["due_date_hint"],
            project_id=payload.project_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    db_task = models.Task(**candidate.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


# ===========================================================================
# Optional single-process run: serve the frontend from this same app.
# Comment this out if you're using the two-process run instead.
# ===========================================================================
# app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")
