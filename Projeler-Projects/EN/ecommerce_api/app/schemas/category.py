from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

_SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


def _strip_text(value: object) -> object:
  if isinstance(value, str):
    return value.strip()
  return value


class CategoryCreate(BaseModel):
  name: str = Field(min_length=1, max_length=100)
  slug: str = Field(min_length=1, max_length=100, pattern=_SLUG_PATTERN)
  description: str | None = None

  @field_validator("name", "slug", mode="before")
  @classmethod
  def strip_fields(cls, value: object) -> object:
    return _strip_text(value)


class CategoryUpdate(BaseModel):
  name: Optional[str] = Field(default=None, min_length=1, max_length=100)
  slug: Optional[str] = Field(default=None, min_length=1, max_length=100, pattern=_SLUG_PATTERN)
  description: Optional[str] = None

  @field_validator("name", "slug", mode="before")
  @classmethod
  def strip_fields(cls, value: object) -> object:
    return _strip_text(value)


  @field_validator("name", "slug")
  @classmethod
  def reject_null(cls, value: Optional[str]) -> str:
    if value is None:
      raise ValueError("Field cannot be null")
    return value


class CategoryResponse(CategoryCreate):
  id: int

  model_config = ConfigDict(from_attributes=True)
