"""Request/response schemas. Validation here mirrors the DB CHECK constraints."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

BorrowerName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class LoanCreate(BaseModel):
    # Reject unknown fields (e.g. a client trying to set "id") instead of ignoring them.
    model_config = ConfigDict(extra="forbid")

    borrower_name: BorrowerName
    amount: Decimal = Field(gt=0, le=Decimal("9999999999.99"), max_digits=12, decimal_places=2)
    interest_rate: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2)
    term_months: int = Field(ge=1, le=480)


class Loan(BaseModel):
    id: int
    borrower_name: str
    # Money is kept as Decimal end-to-end (never float) and serialised as a
    # JSON string, e.g. "250000.00", so no precision is lost.
    amount: Decimal
    interest_rate: Decimal
    term_months: int
    created_at: datetime
