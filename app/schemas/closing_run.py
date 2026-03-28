from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from app.models.closing_run import ClosingStatus


class InitiateClosingRequest(BaseModel):
    fiscal_period_id: int
    initiated_by: Optional[str] = None
    dry_run: bool = False   # If True, preview closing entries without committing


class ClosingRunResponse(BaseModel):
    id: int
    fiscal_period_id: int
    status: ClosingStatus
    initiated_by: Optional[str] = None
    pre_closing_trial_balance: Optional[Dict[str, Any]] = None
    post_closing_trial_balance: Optional[Dict[str, Any]] = None
    income_statement: Optional[Dict[str, Any]] = None
    balance_sheet: Optional[Dict[str, Any]] = None
    closing_entry_ids: Optional[List[int]] = None
    net_income: Optional[str] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
