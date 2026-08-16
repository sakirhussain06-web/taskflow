# TaskFlow — Task Management Platform for Blinkit Dark-Store Engineering Pods

One full-stack app: a FastAPI + SQLAlchemy backend (CRUD, algorithms engine, AI quick-add) and a vanilla HTML/CSS/JS dashboard, sharing one `users` / `projects` / `tasks` database.

## 1. Environment setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Running the app locally (two-process run)

This project uses the **two-process run**.

**Terminal 1 — backend:**
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — frontend:**
```bash
cd frontend
python3 -m http.server 5500
```
Then open `http://127.0.0.1:5500` in your browser.

The frontend's `Fetch` calls (in `script.js`) point at `http://127.0.0.1:8000`, and `app/main.py`'s CORS config explicitly allows `http://127.0.0.1:5500` / `http://localhost:5500`. If you serve the frontend from a different port, update **both** places.

Seed a demo project + user before using the dashboard (the frontend's add-task forms use `project_id = 1`):
```bash
cd backend
python3 seed.py 10
```

## 3. Endpoint list

| Category | Method & Path | Example request | Example response |
|---|---|---|---|
| Create user | `POST /users` | `{"name":"Pod Lead","email":"lead@blinkit.example"}` | `201 {"id":1,"name":"Pod Lead","email":"lead@blinkit.example"}` |
| List users | `GET /users` | — | `200 [{"id":1,"name":"Pod Lead","email":"lead@blinkit.example"}]` |
| Create project | `POST /projects` | `{"name":"Dark Store 12","owner_id":1}` | `201 {"id":1,"name":"Dark Store 12","description":null,"owner_id":1}` |
| List projects | `GET /projects` | — | `200 [{"id":1,"name":"Dark Store 12","description":null,"owner_id":1}]` |
| Create task | `POST /tasks` | `{"title":"Restock shelf","priority":"high","project_id":1}` | `201 {"id":1,"title":"Restock shelf","description":null,"status":"todo","priority":"high","due_date":null,"project_id":1}` |
| List tasks | `GET /tasks` | — | `200 [{"id":1,"title":"Restock shelf", ...}]` |
| Get task by id | `GET /tasks/{id}` | `GET /tasks/1` | `200 {"id":1,"title":"Restock shelf", ...}` or `404 {"detail":"Task not found"}` |
| Update task | `PUT /tasks/{id}` | `{"status":"done"}` | `200 {"id":1, ..., "status":"done"}` |
| Delete task | `DELETE /tasks/{id}` | `DELETE /tasks/1` | `200 {"detail":"Task deleted"}` |
| Project statistics | `GET /projects/{id}/stats` | `GET /projects/1/stats` | `200 {"project_id":1,"task_count":4,"by_status":{"todo":2,"done":2}}` |
| Sorted list | `GET /tasks?sort=priority` | — | `200` — tasks ordered by our own `insertion_sort`, not `ORDER BY` |
| Search | `GET /tasks/search?title=Restock shelf&algo=binary` | — | `200 {"id":1,"title":"Restock shelf", ...}` or `404` |
| Quick-add | `POST /tasks/quick-add` | `{"description":"asap fix the barcode scanner","project_id":1}` | `201 {"id":2,"title":"fix the barcode scanner","priority":"high","due_date":null,"project_id":1, ...}` |

Full status codes: **201** create, **200** read/update/delete success, **404** id not found, **422** validation failure (bad body, or `project_id` that doesn't exist).

## 4. Section 2 — Algorithms write-up

**Complexity:**
- `insertion_sort` — best case **O(n)** (already sorted: one comparison per element, no shifts), worst case **O(n²)** (reverse sorted).
- `binary_search` — best case **O(1)** (target at the midpoint), worst case **O(log n)**.
- `linear_search` — best case **O(1)** (target is the first element), worst case **O(n)**.

**Benchmark results** (synthetic in-memory task dicts, same fields the real endpoints use — `title`, `priority`, `due_date`; regenerate with `python3 benchmark.py`):

```
  size |  insertion_sort_count |  binary_search_count |  linear_search_count
--------------------------------------------------------------------------------
    10 |                    28 |                     3 |                     2
   500 |                 40133 |                     8 |                    63
  3000 |               1517979 |                    11 |                   195
```

**Is sorting-first worth it?** The counted numbers show insertion sort's cost grows roughly quadratically — 10→500 tasks is a ~50x size increase but a ~1400x increase in comparisons, and 500→3000 (6x size) costs another ~38x comparisons. Binary search, by contrast, barely moves (3 → 8 → 11 comparisons across the same range) — it stays near `log2(n)`. Given a pod lists/sorts its tasks many times a day but adds or renames tasks comparatively rarely, paying insertion sort's O(n²) cost on *every* `GET /tasks?sort=priority` call doesn't amortize well once the task list grows past a few hundred rows — a team checking the dashboard 20+ times a day at 3,000 tasks would trigger over 1.5M comparisons per view. In practice this endpoint is fine at the sizes a single dark-store pod actually accumulates (tens to low hundreds of open tasks), but it stops being "free" well before 3,000 rows, which is exactly why the search endpoint separately sorts a lightweight `{id, title}` index rather than re-sorting full task records, and why a production version would cache the sorted order or move sorting into the database for larger pods.

Run the checks: `python3 check_algorithms.py` (10/10 `PASS`, no `FAIL`).
Run the benchmark: `python3 benchmark.py` (writes `benchmark_results.txt`).

## 5. Section 3 — AI Quick-Add

**Prompting technique: zero-shot.** The system message states the parsing task and the three output fields directly (title / priority / due-date hint) with no worked examples embedded in the prompt itself. This was chosen because the actual parsing logic is fully deterministic and rule-based (see `ai_parser.py`) — the "prompt" exists so the optional real-LLM path (behind `USE_REAL_LLM`, off by default) is structured the same way the mock is, not because the mock needs examples to work. A zero-shot instruction keeps token usage minimal (no example transcripts to send on every call) and keeps behavior reliable *for the mock*, since correctness there comes from the fixed algorithm, not from model inference. If the real-LLM path were ever the primary path rather than an optional layer, a few-shot prompt (with 3–5 worked examples like the ones below) would likely improve reliability, since natural-language due-date phrasing varies more than the mock's fixed keyword list allows for.

**Five worked examples** (computed by running the Task 3 algorithm exactly as specified — verify with `python3 -c "from app.ai_parser import mock_parse_task; print(mock_parse_task('...'))"`):

| # | Input | Output |
|---|---|---|
| 1 | `Order more insulated delivery bags, whenever you get a chance` | `{"title": "Order more insulated delivery bags, you get a chance", "priority": "low", "due_date_hint": null}` |
| 2 | `URGENT: restock the freezer aisle before tomorrow's rush` | `{"title": ": restock the freezer aisle before 's rush", "priority": "high", "due_date_hint": "tomorrow"}` |
| 3 | `Call the vendor about the late shipment next Tuesday` | `{"title": "Call the vendor about the late shipment", "priority": "medium", "due_date_hint": "next tuesday"}` |
| 4 | `Low priority: repaint the staff room this weekend` | `{"title": ": repaint the staff room this weekend", "priority": "low", "due_date_hint": null}` |
| 5 | `asap fix the barcode scanner at register 3` | `{"title": "fix the barcode scanner at register 3", "priority": "high", "due_date_hint": null}` |

Note example 2 & 4: stripping removes the exact matched keyword span only ("urgent"/"asap"/"whenever"/"low priority"), which can leave stray punctuation like a leading colon — this is the algorithm's specified behavior, not a bug.

The mock runs with **zero API keys and zero network calls** and is what `/tasks/quick-add` uses by default. `USE_REAL_LLM` (unset by default) would only ever layer on top of it, never replace it, and grading is performed with it off.

## 6. Git workflow

`git log --oneline --graph --all` shows two feature branches (`feature/algorithms-and-schemas`, `feature/api-and-frontend`), each with 2+ commits, both merged into `main` via `--no-ff` merges.

## 7. Repository structure

```
taskflow/
├── backend/
│   ├── app/
│   │   ├── database.py     # engine, session, get_db dependency
│   │   ├── models.py       # User, Project, Task ORM models
│   │   ├── schemas.py      # Pydantic request/response models
│   │   ├── algorithms.py   # Section 2: sort/search + counting wrappers
│   │   ├── ai_parser.py    # Section 3: deterministic mock parser
│   │   └── main.py         # FastAPI app: all endpoints, CORS, middleware
│   ├── requirements.txt
│   ├── seed.py
│   ├── check_algorithms.py
│   └── benchmark.py
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── script.js
└── README.md
```
