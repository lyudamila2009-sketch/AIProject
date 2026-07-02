from datetime import datetime,date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator, ConfigDict


# ---------------------------------------------------------------------------
# Вспомогательные типы
# ---------------------------------------------------------------------------

class Priority(str, Enum):
    """Допустимые значения приоритета задачи."""
    low    = "low"
    medium = "medium"
    high   = "high"


# ---------------------------------------------------------------------------
# Старые модели (общая система задач)
# ---------------------------------------------------------------------------

class TaskCreate(BaseModel):
    """Модель входных данных для создания задачи."""

    title: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Название задачи (от 3 до 100 символов)",
        examples=["Написать документацию"],
    )
    description: Optional[str] = Field(
        default=None,
        description="Подробное описание задачи",
        examples=["Описать все эндпоинты API в формате OpenAPI"],
    )
    priority: int = Field(
        ...,
        ge=1,
        le=5,
        description="Приоритет задачи от 1 (низкий) до 5 (критический)",
        examples=[3],
    )

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        """Проверяет, что title не состоит только из пробелов."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Поле title не может состоять только из пробелов")
        return stripped

    @field_validator("description")
    @classmethod
    def description_strip_whitespace(cls, value: Optional[str]) -> Optional[str]:
        """Убирает лишние пробелы по краям описания."""
        if value is not None:
            return value.strip() or None
        return value


class TaskResponse(BaseModel):
    """Модель ответа с полными данными задачи."""

    model_config = ConfigDict(
        json_encoders={datetime: lambda dt: dt.isoformat()},
    )

    id: int = Field(
        ...,
        gt=0,
        description="Уникальный идентификатор задачи",
        examples=[42],
    )
    title: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Название задачи",
        examples=["Написать документацию"],
    )
    description: Optional[str] = Field(
        default=None,
        description="Подробное описание задачи",
        examples=["Описать все эндпоинты API в формате OpenAPI"],
    )
    priority: int = Field(
        ...,
        ge=1,
        le=5,
        description="Приоритет задачи от 1 (низкий) до 5 (критический)",
        examples=[3],
    )
    created_at: datetime = Field(
        ...,
        description="Дата и время создания задачи в формате ISO 8601",
        examples=["2024-05-20T14:30:00"],
    )

# ---------------------------------------------------------------------------
# Новые модели — задачи внутри проекта (POST /api/v1/projects/{project_id}/tasks)
# ---------------------------------------------------------------------------

class ProjectTaskCreate(BaseModel):
    """Тело запроса для создания задачи в проекте."""

    title: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Название задачи (3–100 символов)",
        examples=["Настроить CI/CD"],
    )
    description: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Описание задачи (не более 1000 символов)",
        examples=["Настроить GitHub Actions для автодеплоя"],
    )
    priority: Priority = Field(
        ...,
        description="Приоритет: low | medium | high",
        examples=["medium"],
    )
    deadline: Optional[date] = Field(
        default=None,
        description="Дедлайн в формате ISO 8601 (YYYY-MM-DD)",
        examples=["2024-12-31"],
    )

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Поле title не может состоять только из пробелов")
        return stripped

    @field_validator("description")
    @classmethod
    def description_strip_or_none(cls, value: Optional[str]) -> Optional[str]:
        if value is not None:
            return value.strip() or None
        return value


class ProjectTaskResponse(BaseModel):
    """Тело ответа после успешного создания задачи в проекте."""

    model_config = ConfigDict(
        json_encoders={
            datetime: lambda dt: dt.isoformat(),
            date:     lambda d:  d.isoformat(),
        },
    )

    id: int = Field(..., description="ID задачи, присвоенный хранилищем", examples=[7])
    title: str = Field(..., examples=["Настроить CI/CD"])
    priority: Priority = Field(..., examples=["medium"])
    deadline: Optional[date] = Field(default=None, examples=["2024-12-31"])
    created_at: datetime = Field(
        ...,
        description="Дата и время создания (ISO 8601)",
        examples=["2024-05-20T14:30:00+00:00"],
    )
