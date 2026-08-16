// ============================================================================
// TaskFlow dashboard logic.
// Talks to the real FastAPI backend over Fetch. localStorage is only a
// read-through CACHE of backend data (Task 14) -- never a substitute for it.
// ============================================================================

const API_BASE = "http://127.0.0.1:8000"; // change if your backend runs elsewhere
const CACHE_KEY = "taskflow:cachedTasks";
const DEFAULT_PROJECT_ID = 1; // demo project id used by the add-task forms

const addTaskForm = document.getElementById("addTaskForm");
const titleInput = document.getElementById("titleInput");
const titleError = document.getElementById("titleError");
const dueDateInput = document.getElementById("dueDateInput");
const priorityInput = document.getElementById("priorityInput");

const quickAddForm = document.getElementById("quickAddForm");
const quickAddInput = document.getElementById("quickAddInput");

const sortSelect = document.getElementById("sortSelect");
const taskListContainer = document.getElementById("taskListContainer");
const loadStatus = document.getElementById("loadStatus");
const statTotal = document.getElementById("statTotal");
const statHigh = document.getElementById("statHigh");

let currentTasks = [];

// ----------------------------------------------------------------------
// Cache helpers (Task 14)
// ----------------------------------------------------------------------
function readCache() {
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch (err) {
    return [];
  }
}

function writeCache(tasks) {
  localStorage.setItem(CACHE_KEY, JSON.stringify(tasks));
}

// ----------------------------------------------------------------------
// Rendering -- createElement/appendChild only, textContent for user data
// ----------------------------------------------------------------------
function renderTasks(tasks) {
  taskListContainer.innerHTML = ""; // clearing is fine; only user-supplied
                                     // values must avoid innerHTML below

  if (!tasks.length) {
    const empty = document.createElement("p");
    empty.className = "task-list__empty";
    empty.textContent = "No tasks yet. Add one on the left, or try quick add.";
    taskListContainer.appendChild(empty);
    updateStats(tasks);
    return;
  }

  tasks.forEach((task) => {
    const item = document.createElement("div");
    item.className = "task-item";
    item.dataset.taskId = task.id;

    const badge = document.createElement("span");
    badge.className = `task-item__priority task-item__priority--${task.priority}`;
    badge.textContent = task.priority;

    const body = document.createElement("div");
    body.className = "task-item__body";

    const titleEl = document.createElement("div");
    titleEl.className = "task-item__title";
    titleEl.textContent = task.title; // safe: textContent, never innerHTML

    const metaEl = document.createElement("div");
    metaEl.className = "task-item__meta";
    metaEl.textContent = task.due_date ? `due: ${task.due_date}` : "no due date";

    body.appendChild(titleEl);
    body.appendChild(metaEl);

    const actions = document.createElement("div");
    actions.className = "task-item__actions";

    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.textContent = "Edit";
    editBtn.addEventListener("click", () => startEdit(task, item));

    const deleteBtn = document.createElement("button");
    deleteBtn.type = "button";
    deleteBtn.textContent = "Delete";
    deleteBtn.addEventListener("click", () => deleteTask(task.id));

    actions.appendChild(editBtn);
    actions.appendChild(deleteBtn);

    item.appendChild(badge);
    item.appendChild(body);
    item.appendChild(actions);

    taskListContainer.appendChild(item);
  });

  updateStats(tasks);
}

function updateStats(tasks) {
  statTotal.textContent = tasks.length;
  statHigh.textContent = tasks.filter((t) => t.priority === "high").length;
}

function startEdit(task, itemEl) {
  itemEl.innerHTML = "";

  const input = document.createElement("input");
  input.type = "text";
  input.value = task.title;

  const saveBtn = document.createElement("button");
  saveBtn.type = "button";
  saveBtn.textContent = "Save";
  saveBtn.addEventListener("click", () => {
    const newTitle = input.value.trim();
    if (!newTitle) {
      input.focus();
      return;
    }
    updateTask(task.id, { title: newTitle });
  });

  const cancelBtn = document.createElement("button");
  cancelBtn.type = "button";
  cancelBtn.textContent = "Cancel";
  cancelBtn.addEventListener("click", () => renderTasks(currentTasks));

  itemEl.appendChild(input);
  itemEl.appendChild(saveBtn);
  itemEl.appendChild(cancelBtn);
}

// ----------------------------------------------------------------------
// Backend calls (Fetch API)
// ----------------------------------------------------------------------
async function loadTasks() {
  const sortValue = sortSelect.value;
  const url = sortValue
    ? `${API_BASE}/tasks?sort=${encodeURIComponent(sortValue)}`
    : `${API_BASE}/tasks`;

  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`Failed to load tasks: ${response.status}`);
    const tasks = await response.json();
    currentTasks = tasks;
    writeCache(tasks);
    renderTasks(tasks);
    loadStatus.textContent = "";
  } catch (err) {
    loadStatus.textContent =
      "Could not reach the backend. Showing cached tasks (start the API to sync).";
  }
}

async function createTask(payload) {
  const response = await fetch(`${API_BASE}/tasks`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw new Error("Failed to create task");
  await loadTasks();
}

async function quickAddTask(description) {
  const response = await fetch(`${API_BASE}/tasks/quick-add`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ description, project_id: DEFAULT_PROJECT_ID }),
  });
  if (!response.ok) throw new Error("Failed to quick-add task");
  await loadTasks();
}

async function updateTask(taskId, patch) {
  const response = await fetch(`${API_BASE}/tasks/${taskId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
  if (!response.ok) throw new Error("Failed to update task");
  await loadTasks();
}

async function deleteTask(taskId) {
  const response = await fetch(`${API_BASE}/tasks/${taskId}`, { method: "DELETE" });
  if (!response.ok) throw new Error("Failed to delete task");
  await loadTasks();
}

// ----------------------------------------------------------------------
// Add-task form: client-side validation + preventDefault (Tasks 12, 13)
// ----------------------------------------------------------------------
addTaskForm.addEventListener("submit", (event) => {
  event.preventDefault();

  const title = titleInput.value.trim();
  if (!title) {
    titleError.textContent = "Title is required.";
    return;
  }
  titleError.textContent = "";

  createTask({
    title,
    due_date: dueDateInput.value.trim() || null,
    priority: priorityInput.value,
    project_id: DEFAULT_PROJECT_ID,
  }).catch(() => {
    titleError.textContent = "Could not save task -- check the backend is running.";
  });

  addTaskForm.reset();
});

titleInput.addEventListener("input", () => {
  if (titleInput.value.trim()) {
    titleError.textContent = "";
  }
});

quickAddForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const description = quickAddInput.value.trim();
  if (!description) return;
  quickAddTask(description).catch(() => {
    loadStatus.textContent = "Quick add failed -- check the backend is running.";
  });
  quickAddForm.reset();
});

sortSelect.addEventListener("change", loadTasks);

// ----------------------------------------------------------------------
// Initial load: render cached tasks immediately, then sync with backend
// ----------------------------------------------------------------------
renderTasks(readCache());
loadTasks();
