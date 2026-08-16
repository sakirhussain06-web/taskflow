"""
Seeds the TaskFlow database with a user, a couple of projects, and a
configurable number of tasks -- reusing the real Task/Project/User models
and session, per Section 2 Task 5.

Usage:
    python3 seed.py            # seeds a small default sample set
    python3 seed.py 500        # seeds 500 tasks into a fresh demo project
"""
import random
import sys

from app.database import SessionLocal, engine
from app import models

models.Base.metadata.create_all(bind=engine)

TITLES = [
    "Restock shelf", "Fix printer", "Update inventory", "Train new hire",
    "Audit cold storage", "Review delivery routes", "Check expiry dates",
    "Clean loading dock", "Reconcile cash drawer", "Update price tags",
]
PRIORITIES = ["low", "medium", "high"]
STATUSES = ["todo", "in_progress", "done"]


def seed(n_tasks: int = 10):
    db = SessionLocal()
    try:
        user = db.query(models.User).filter(models.User.email == "lead@blinkit.example").first()
        if not user:
            user = models.User(name="Pod Lead", email="lead@blinkit.example")
            db.add(user)
            db.commit()
            db.refresh(user)

        project = models.Project(
            name=f"Demo Project ({n_tasks} tasks)",
            description="Seeded for algorithm benchmarking",
            owner_id=user.id,
        )
        db.add(project)
        db.commit()
        db.refresh(project)

        for i in range(n_tasks):
            task = models.Task(
                title=f"{random.choice(TITLES)} #{i}",
                status=random.choice(STATUSES),
                priority=random.choice(PRIORITIES),
                due_date=random.choice([None, "next friday", "tomorrow", "2026-09-01"]),
                project_id=project.id,
            )
            db.add(task)
        db.commit()
        print(f"Seeded {n_tasks} tasks into project id={project.id} ({project.name})")
    finally:
        db.close()


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    seed(n)
