"""Domain models."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Product(BaseModel):
    """A product that can be stocked. SKUs are upper-case and unique."""

    model_config = ConfigDict(frozen=True)

    sku: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1)
    unit_price: Decimal = Field(ge=0, decimal_places=2)
    reorder_level: int | None = Field(default=None, ge=0, strict=True)

    @field_validator("sku")
    @classmethod
    def _normalise_sku(cls, value: str) -> str:
        value = value.strip().upper()
        if not value.replace("-", "").isalnum():
            raise ValueError("sku may contain only letters, digits and '-'")
        return value
