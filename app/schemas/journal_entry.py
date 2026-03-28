from datetime import datetime, date
from typing import Optional, List
from decimal import Decimal
from pydantic import BaseModel, Field, model_validator
from app.models.journal_entry import EntryType


class JournalEntryLineCreate(BaseModel):
    account_id: int
    debit_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    credit_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    description: Optional[str] = None

    @model_validator(mode="after")
    def check_amounts(self) -> "JournalEntryLineCreate":
        if self.debit_amount == 0 and self.credit_amount == 0:
            raise ValueError("Each line must have either a debit or credit amount")
        if self.debit_amount > 0 and self.credit_amount > 0:
            raise ValueError("A line cannot have both debit and credit amounts")
        return self


class JournalEntryLineResponse(BaseModel):
    id: int
    account_id: int
    debit_amount: Decimal
    credit_amount: Decimal
    description: Optional[str] = None

    class Config:
        from_attributes = True


class JournalEntryCreate(BaseModel):
    fiscal_period_id: int
    entry_date: date
    entry_type: EntryType = EntryType.REGULAR
    description: str = Field(..., min_length=1)
    reference: Optional[str] = None
    created_by: Optional[str] = None
    lines: List[JournalEntryLineCreate] = Field(..., min_length=2)

    @model_validator(mode="after")
    def check_balanced(self) -> "JournalEntryCreate":
        total_debits = sum(line.debit_amount for line in self.lines)
        total_credits = sum(line.credit_amount for line in self.lines)
        if abs(total_debits - total_credits) >= Decimal("0.01"):
            raise ValueError(
                f"Journal entry must be balanced. Debits: {total_debits}, Credits: {total_credits}"
            )
        return self


class JournalEntryUpdate(BaseModel):
    description: Optional[str] = None
    reference: Optional[str] = None


class JournalEntryResponse(BaseModel):
    id: int
    entry_number: str
    fiscal_period_id: int
    entry_date: date
    entry_type: EntryType
    description: str
    reference: Optional[str] = None
    is_posted: bool
    posted_at: Optional[datetime] = None
    posted_by: Optional[str] = None
    created_by: Optional[str] = None
    lines: List[JournalEntryLineResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
