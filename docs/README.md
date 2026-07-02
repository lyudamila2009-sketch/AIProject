# Task Management API — Документация

REST API сервис для управления задачами, построенный на **FastAPI** + **Pydantic v2**.

---

## Содержание

1. [Структура проекта](#структура-проекта)
2. [Pydantic-модели](#pydantic-модели)
3. [Валидация данных](#валидация-данных)
4. [Эндпоинты](#эндпоинты)
5. [Коды ответов](#коды-ответов)
6. [Примеры запросов](#примеры-запросов)
7. [Спецификация OpenAPI](#спецификация-openapi)

---

## Структура проекта

```
.
├── api/                  # FastAPI роуты и приложение
├── services/             # Бизнес-логика (сервисный слой)
├── config/               # Конфигурация приложения
├── models/
│   ├── __init__.py
│   └── task.py           # Pydantic-модели задач
├── docs/
│   ├── README.md         # Документация (этот файл)
│   └── openapi.yaml      # Спецификация OpenAPI 3.0
└── main.py               # Точка входа, регистрация роутов
```

---

## Pydantic-модели

Все модели находятся в `models/task.py`.
> ⚠️ Файл содержит **только Pydantic-модели** — экземпляр `FastAPI` (`app`) объявлен исключительно в `main.py`.

---

### `Priority` — перечисление приоритетов

```python
class Priority(str, Enum):
    low    = "low"
    medium = "medium"
    high   = "high"
```

Наследует `str` — значения сериализуются как строки и принимаются в JSON
без дополнительных преобразований. Используется в моделях задач проекта.

---

### `TaskCreate` — создание задачи (общая)

Модель входных данных для эндпоинта `POST /tasks`.

| Поле          | Тип           | Обязательное | Ограничения              |
|---------------|---------------|:------------:|--------------------------|
| `title`       | `str`         | ✅           | 3–100 символов           |
| `description` | `str \| null` | ❌           | без ограничений по длине |
| `priority`    | `int`         | ✅           | от 1 до 5 включительно   |

---

### `TaskResponse` — ответ (общая задача)

Модель ответа для `POST /tasks` и `GET /tasks/{task_id}`.

| Поле          | Тип           | Описание                         |
|---------------|---------------|----------------------------------|
| `id`          | `int`         | Уникальный ID задачи (> 0)       |
| `title`       | `str`         | Название задачи                  |
| `description` | `str \| null` | Описание задачи                  |
| `priority`    | `int`         | Приоритет 1–5                    |
| `created_at`  | `str`         | Дата создания в формате ISO 8601 |

---

### `ProjectTaskCreate` — создание задачи в проекте

Модель входных данных для `POST /api/v1/projects/{project_id}/tasks`.

| Поле          | Тип            | Обязательное | Ограничения                       |
|---------------|----------------|:------------:|-----------------------------------|
| `title`       | `str`          | ✅           | 3–100 символов                    |
| `description` | `str \| null`  | ❌           | до 1000 символов                  |
| `priority`    | `Priority`     | ✅           | `"low"` \| `"medium"` \| `"high"` |
| `deadline`    | `date \| null` | ❌           | формат `YYYY-MM-DD` (ISO 8601)    |

---

### `ProjectTaskResponse` — ответ (задача проекта)

Модель ответа для `POST /api/v1/projects/{project_id}/tasks`.

| Поле         | Тип            | Описание                          |
|--------------|----------------|-----------------------------------|
| `id`         | `int`          | ID задачи, присвоенный хранилищем |
| `title`      | `str`          | Название задачи                   |
| `priority`   | `Priority`     | Приоритет: low / medium / high    |
| `deadline`   | `date \| null` | Дедлайн в формате `YYYY-MM-DD`    |
| `created_at` | `datetime`     | Дата создания в формате ISO 8601  |

---

## Валидация данных

Валидация происходит автоматически при получении запроса.
При нарушении любого правила FastAPI возвращает **422 Unprocessable Entity**
с подробным описанием каждой ошибки.

---

### Встроенная валидация через `Field`

| Параметр     | Применяется к                 | Смысл                         |
|--------------|-------------------------------|-------------------------------|
| `min_length` | `title`                       | Минимальная длина строки      |
| `max_length` | `title`, `description`        | Максимальная длина строки     |
| `ge`         | `priority` (int)              | Значение ≥ нижней границы     |
| `le`         | `priority` (int)              | Значение ≤ верхней границы    |
| `gt`         | `id`                          | Значение строго > 0           |

---

### Кастомная валидация через `@field_validator`

#### `title_must_not_be_blank`
Применяется к: `TaskCreate`, `ProjectTaskCreate`

```
"   "           →  ValidationError: title не может состоять только из пробелов
"  Fix bug  "   →  "Fix bug"   (автоматический strip)
```

#### `description_strip_whitespace` / `description_strip_or_none`
Применяется к: `TaskCreate`, `ProjectTaskCreate`

```
"  Описание  "  →  "Описание"  (strip пробелов по краям)
"    "          →  null         (пустая строка после strip → None)
null            →  null         (без изменений)
```

---

### Валидация перечисления `Priority`

```
"low"      →  Priority.low      ✅
"medium"   →  Priority.medium   ✅
"high"     →  Priority.high     ✅
"critical" →  422 ValidationError  ❌
```

---

### Сериализация дат → ISO 8601

`datetime` и `date` сериализуются через `ConfigDict`:

```python
model_config = ConfigDict(
    json_encoders={
        datetime: lambda dt: dt.isoformat(),  # "2024-05-20T14:30:00+00:00"
        date:     lambda d:  d.isoformat(),   # "2024-12-31"
    }
)
```

---

## Эндпоинты

### `GET /` — проверка работоспособности

Возвращает базовую информацию о сервисе. Используется как health check.

**Ответ `200 OK`:**

```json
{
  "service": "Task Management API",
  "version": "1.0.0",
  "status": "ok",
  "docs": "/docs"
}
```

---

### `POST /tasks` — создать задачу

Создаёт новую задачу. `id` и `created_at` генерируются на сервере.

**Тело запроса:**

```json
{
  "title": "Написать тесты",
  "description": "Покрыть unit-тестами все сервисы",
  "priority": 3
}
```

**Ответ `201 Created`:**

```json
{
  "id": 1,
  "title": "Написать тесты",
  "description": "Покрыть unit-тестами все сервисы",
  "priority": 3,
  "created_at": "2024-05-20T14:30:00+00:00"
}
```

---

### `GET /tasks/{task_id}` — получить задачу по ID

Возвращает задачу по числовому идентификатору.

**Path-параметр:**

| Параметр  | Тип   | Описание                |
|-----------|-------|-------------------------|
| `task_id` | `int` | ID задачи (обязательно) |

**Ответ `200 OK`:**

```json
{
  "id": 1,
  "title": "Написать тесты",
  "description": "Покрыть unit-тестами все сервисы",
  "priority": 3,
  "created_at": "2024-05-20T14:30:00+00:00"
}
```

**Ответ `404 Not Found`:**

```json
{
  "detail": "Task with id=42 not found"
}
```

---

### `POST /api/v1/projects/{project_id}/tasks` — создать задачу в проекте

Создаёт задачу внутри указанного проекта.
Если проект не найден — возвращает `404`.

Доступные проекты в заглушке хранилища:

| ID | Название        |
|----|------------------|
| 1  | Backend API      |
| 2  | Mobile App       |
| 3  | Data Pipeline    |

**Path-параметр:**

| Параметр     | Тип   | Описание                 |
|--------------|-------|--------------------------|
| `project_id` | `int` | ID проекта (обязательно) |

**Тело запроса:**

```json
{
  "title": "Настроить CI/CD",
  "description": "Настроить GitHub Actions для автодеплоя",
  "priority": "high",
  "deadline": "2024-12-31"
}
```

**Ответ `201 Created`:**

```json
{
  "id": 7,
  "title": "Настроить CI/CD",
  "priority": "high",
  "deadline": "2024-12-31",
  "created_at": "2024-05-20T14:30:00+00:00"
}
```

**Ответ `404 Not Found`:**

```json
{
  "detail": "Project not found"
}
```

---

## Коды ответов

| Код   | Статус               | Когда возникает                                      |
|-------|----------------------|------------------------------------------------------|
| `200` | OK                   | Запрос выполнен успешно (`GET`)                      |
| `201` | Created              | Задача успешно создана (`POST`)                      |
| `404` | Not Found            | Задача или проект с указанным ID не существует       |
| `422` | Unprocessable Entity | Тело запроса не прошло валидацию Pydantic            |

---

## Примеры запросов

### cURL

```bash
# Health check
curl "http://localhost:8000/"

# Создать задачу
curl -X POST "http://localhost:8000/tasks" \
     -H "Content-Type: application/json" \
     -d '{"title": "Написать тесты", "priority": 3}'

# Получить задачу по ID
curl "http://localhost:8000/tasks/1"

# Создать задачу в проекте
curl -X POST "http://localhost:8000/api/v1/projects/1/tasks" \
     -H "Content-Type: application/json" \
     -d '{"title": "Настроить CI/CD", "priority": "high", "deadline": "2024-12-31"}'
```

### HTTPie

```bash
# Health check
http GET localhost:8000/

# Создать задачу
http POST localhost:8000/tasks title="Написать тесты" priority:=3

# Получить задачу по ID
http GET localhost:8000/tasks/1

# Создать задачу в проекте
http POST localhost:8000/api/v1/projects/1/tasks \
     title="Настроить CI/CD" priority="high" deadline="2024-12-31"
```

### Запуск сервера

```bash
uvicorn main:app --reload
```

После запуска интерактивная документация доступна по адресам:

- **Swagger UI** → http://localhost:8000/docs
- **ReDoc**      → http://localhost:8000/redoc

---

## Спецификация OpenAPI

Файл `docs/openapi.yaml` содержит полную спецификацию **OpenAPI 3.0.3**,
сгенерированную вручную на основе кода и актуальную на текущий момент.

### Что описано в спецификации

| Раздел | Содержимое |
|---|---|
| `info` | Название, версия, контакт |
| `servers` | Локальный сервер `http://localhost:8000` |
| `tags` | `health`, `tasks`, `project-tasks` |
| `paths` | Все 4 эндпоинта с параметрами, телами и ответами |
| `components/schemas` | 7 схем: `HealthResponse`, `Priority`, `TaskCreate`, `TaskResponse`, `ProjectTaskCreate`, `ProjectTaskResponse`, `ValidationError`, `ErrorDetail` |

### Как загрузить в Swagger UI

**Вариант 1 — встроенный FastAPI** (автогенерация):
```bash
uvicorn main:app --reload
# открыть http://localhost:8000/docs
```

**Вариант 2 — онлайн-редактор** [editor.swagger.io](https://editor.swagger.io):
```
File → Import file → выбрать docs/openapi.yaml
```

**Вариант 3 — локальный Swagger UI через Docker**:
```bash
docker run -p 8080:8080 \
  -e SWAGGER_JSON=/docs/openapi.yaml \
  -v $(pwd)/docs:/docs \
  swaggerapi/swagger-ui
# открыть http://localhost:8080
```
