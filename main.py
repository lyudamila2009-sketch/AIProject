from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException

from models.task import (
    TaskCreate,
    TaskResponse,
    ProjectTaskCreate,
    ProjectTaskResponse,
)

app = FastAPI(
    title="Task Management API",
    description="API для управления задачами",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# Корневой маршрут
# ---------------------------------------------------------------------------

@app.get("/", summary="Корень API", tags=["health"])
def root() -> dict:
    """Проверка работоспособности сервиса."""
    return {
        "service": "Task Management API",
        "version": "1.0.0",
        "status": "ok",
        "docs": "/docs",
    }


# ---------------------------------------------------------------------------
# Заглушки хранилища (без ORM и реальной БД)
# ---------------------------------------------------------------------------

# Существующие проекты: project_id → название
_projects: dict[int, str] = {
    1: "Backend API",
    2: "Mobile App",
    3: "Data Pipeline",
}

# Задачи проектов: project_id → список задач
_project_tasks: dict[int, list[dict]] = {1: [], 2: [], 3: []}

# Счётчик ID для старых задач и задач проектов (общий)
_id_counter: int = 0

# Старое хранилище задач (без проекта)
_fake_db: dict[int, dict] = {}


# ---------------------------------------------------------------------------
# Старые эндпоинты
# ---------------------------------------------------------------------------

@app.post(
    "/tasks",
    response_model=TaskResponse,
    status_code=201,
    summary="Создать задачу",
)
def create_task(task: TaskCreate) -> TaskResponse:
    """Создаёт новую задачу и возвращает её с присвоенным id и временем создания."""
    global _id_counter
    _id_counter += 1

    record = {
        "id": _id_counter,
        "title": task.title,
        "description": task.description,
        "priority": task.priority,
        "created_at": datetime.now(tz=timezone.utc),
    }
    _fake_db[_id_counter] = record
    return TaskResponse(**record)


@app.get(
    "/tasks/{task_id}",
    response_model=TaskResponse,
    summary="Получить задачу по id",
    responses={
        200: {"description": "Задача найдена"},
        404: {
            "description": "Задача не найдена",
            "content": {
                "application/json": {
                    "example": {"detail": "Task with id=42 not found"}
                }
            },
        },
    },
)
def get_task(task_id: int) -> TaskResponse:
    """
    Возвращает задачу по её идентификатору.

    - **task_id** — уникальный числовой ID задачи (path-параметр)
    - Возвращает **200** и объект задачи, если задача найдена
    - Возвращает **404**, если задача с таким ID не существует
    """
    record = _fake_db.get(task_id)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail=f"Task with id={task_id} not found",
        )
    return TaskResponse(**record)


# ---------------------------------------------------------------------------
# Новый эндпоинт: создание задачи в проекте
# ---------------------------------------------------------------------------

@app.post(
    "/api/v1/projects/{project_id}/tasks",
    response_model=ProjectTaskResponse,
    status_code=201,
    summary="Создать задачу в проекте",
    responses={
        404: {"description": "Project not found",  "content": {"application/json": {"example": {"detail": "Project not found"}}}},
        422: {"description": "Validation error"},
    },
)
def create_project_task(
    project_id: int,
    task: ProjectTaskCreate,
) -> ProjectTaskResponse:
    """
    Создаёт задачу внутри проекта.

    - **project_id** — ID существующего проекта (путь)
    - **title** — название задачи, 3–100 символов
    - **description** — описание, до 1000 символов (опционально)
    - **priority** — приоритет: `low` | `medium` | `high`
    - **deadline** — дедлайн в формате `YYYY-MM-DD` (опционально)
    """
    # 404 — проект не найден
    if project_id not in _projects:
        raise HTTPException(status_code=404, detail="Project not found")

    global _id_counter
    _id_counter += 1

    # ID присваивает «БД» (заглушка), а не бизнес-логика
    record: dict = {
        "id":         _id_counter,
        "title":      task.title,
        "priority":   task.priority,
        "deadline":   task.deadline,
        "created_at": datetime.now(tz=timezone.utc),
    }

    _project_tasks[project_id].append(record)

    return ProjectTaskResponse(**record)
