from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, Field, model_validator
from app.models.fiscal_period import PeriodStatus


class FiscalPeriodBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="e.g. FY 2024")
    fiscal_year: int = Field(..., ge=2000, le=2100)
    start_date: date
    end_date: date
    notes: Optional[str] = None

    @model_validator(mode="after")
    def check_dates(self) -> "FiscalPeriodBase":
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class FiscalPeriodCreate(FiscalPeriodBase):
    pass


class FiscalPeriodUpdate(BaseModel):
    name: Optional[str] = None
    notes: Optional[str] = None


class FiscalPeriodResponse(FiscalPeriodBase):
    id: int
    status: PeriodStatus
    closed_at: Optional[datetime] = None
    closed_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
