"""What clients may send and what they get back for items."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import (
    MISSING,
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)


def to_two_places(price: Decimal) -> Decimal:
    """Turn 9.5 into 9.50, so that prices always look the same."""
    return price.quantize(Decimal("0.01"))


Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Description = Annotated[str, StringConstraints(max_length=500)]
Price = Annotated[
    Decimal,
    Field(gt=0, max_digits=12, decimal_places=2),
    AfterValidator(to_two_places),
]


class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    description: Description | None = None
    price: Price
    in_stock: bool = True


class ItemUpdate(BaseModel):
    """A partial update. Fields that are not sent stay MISSING.

    Only `description` accepts null, which clears it.
    """

    model_config = ConfigDict(extra="forbid")

    name: Name | MISSING = MISSING
    description: Description | MISSING | None = MISSING
    price: Price | MISSING = MISSING
    in_stock: bool | MISSING = MISSING


class ItemRead(BaseModel):
    # Lets us build this model from the Item dataclass.
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    price: Decimal
    in_stock: bool
    created_at: datetime
    updated_at: datetime
