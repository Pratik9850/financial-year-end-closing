from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.closing_run import InitiateClosingRequest, ClosingRunResponse
from app.services.closing_service import ClosingService
from app.models.closing_run import ClosingRun
from app.core.exceptions import FiscalPeriodNotFoundException
from typing import List

router = APIRouter()


@router.post("/initiate", response_model=ClosingRunResponse)
def initiate_year_end_closing(
    request: InitiateClosingRequest,
    db: Session = Depends(get_db),
):
    """
    Initiate the year-end closing process for a fiscal period.

    This will:
    1. Generate a pre-closing trial balance
    2. Post closing entries (Revenue → Income Summary → Retained Earnings)
    3. Post closing entries for Expenses
    4. Generate income statement and balance sheet
    5. Mark the fiscal period as CLOSED

    Set `dry_run=true` to preview the closing without committing any changes.
    """
    service = ClosingService(db)
    result = service.initiate_closing(
        fiscal_period_id=request.fiscal_period_id,
        initiated_by=request.initiated_by,
        dry_run=request.dry_run,
    )
    return result


@router.get("/trial-balance/{fiscal_period_id}")
def get_trial_balance(fiscal_period_id: int, db: Session = Depends(get_db)):
    """
    Generate a trial balance for a fiscal period at any time (read-only).
    """
    service = ClosingService(db)
    return service.generate_trial_balance(fiscal_period_id)


@router.get("/runs", response_model=List[ClosingRunResponse])
def list_closing_runs(
    fiscal_period_id: int = Query(...),
    db: Session = Depends(get_db),
):
    """List all closing runs for a fiscal period."""
    runs = (
        db.query(ClosingRun)
        .filter(ClosingRun.fiscal_period_id == fiscal_period_id)
        .order_by(ClosingRun.created_at.desc())
        .all()
    )
    return runs


@router.get("/runs/{run_id}", response_model=ClosingRunResponse)
def get_closing_run(run_id: int, db: Session = Depends(get_db)):
    """Get a specific closing run by ID."""
    from fastapi import HTTPException
    run = db.query(ClosingRun).filter(ClosingRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail=f"Closing run {run_id} not found")
    return run
