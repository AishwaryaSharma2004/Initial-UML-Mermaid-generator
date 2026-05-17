from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.domain.diagram_types import normalize_diagram_types


class GenerateRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=100)
    project_name: str = Field(min_length=1, max_length=200)
    prompt: str = Field(min_length=1, max_length=20000)
    diagram_types: list[str] = Field(min_length=1, max_length=14)
    model: str | None = Field(default=None, max_length=200)

    @field_validator("user_id", "project_name", "prompt", mode="before")
    @classmethod
    def strip_strings(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("must be a string")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be empty")
        return cleaned

    @field_validator("diagram_types")
    @classmethod
    def validate_diagram_types(cls, value: list[str]) -> list[str]:
        return normalize_diagram_types(value)

