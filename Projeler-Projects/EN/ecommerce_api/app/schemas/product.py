from typing import Optional
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductBase(BaseModel):
  name: str = Field(min_length=1, max_length=200)
  description: Optional[str] = None
  price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
  stock: int = Field(ge=0)
  category_id: int = Field(gt=0)

  @field_validator("name", mode="before")
  @classmethod
  def strip_name(cls, value: object) -> object:
    if isinstance(value, str):
      return value.strip()
    return value


class ProductCreate(ProductBase):
  pass


class ProductUpdate(BaseModel):
  name: Optional[str] = Field(default=None, min_length=1, max_length=200)
  description: Optional[str] = None
  price: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
  stock: Optional[int] = Field(default=None, ge=0)
  category_id: Optional[int] = Field(default=None, gt=0)

  @field_validator("name", mode="before")
  @classmethod
  def strip_name(cls, value: object) -> object:
    if isinstance(value, str):
      return value.strip()
    return value


  @field_validator("name", "price", "stock", "category_id")
  @classmethod
  def reject_null(cls, value):
    if value is None:
      raise ValueError("Field cannot be null")
    return value


class ProductResponse(ProductBase):
  id: int

  model_config = ConfigDict(from_attributes=True)
