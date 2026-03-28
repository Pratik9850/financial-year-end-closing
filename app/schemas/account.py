from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from app.models.account import AccountType


class AccountBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=20, description="Unique account code e.g. 1001")
    name: str = Field(..., min_length=1, max_length=255)
    account_type: AccountType
    description: Optional[str] = None
    normal_balance: str = Field(..., pattern="^(DEBIT|CREDIT)$")
    parent_id: Optional[int] = None
    is_active: bool = True


class AccountCreate(AccountBase):
    pass


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    parent_id: Optional[int] = None


class AccountResponse(AccountBase):
    id: int
    is_system: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
