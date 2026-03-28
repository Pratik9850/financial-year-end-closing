from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.closing_service import ClosingService
from app.models.closing_run import ClosingRun, ClosingStatus
from fastapi import HTTPException

router = APIRouter()


@router.get("/income-statement/{fiscal_period_id}")
def get_income_statement(fiscal_period_id: int, db: Session = Depends(get_db)):
    """
    Get the Income Statement for a closed period (from the closing run snapshot),
    or generate a live preview for an open period.
    """
    closed_run = (
        db.query(ClosingRun)
        .filter(
            ClosingRun.fiscal_period_id == fiscal_period_id,
            ClosingRun.status == ClosingStatus.COMPLETED,
        )
        .order_by(ClosingRun.completed_at.desc())
        .first()
    )
    if closed_run and closed_run.income_statement:
        return closed_run.income_statement

    # Live preview for open periods
    service = ClosingService(db)
    tb = service.generate_trial_balance(fiscal_period_id)
    from decimal import Decimal
    total_revenue = sum(
        Decimal(str(r["balance"])) for r in tb["rows"] if r["account_type"] == "REVENUE"
    )
    total_expenses = sum(
        Decimal(str(abs(r["balance"]))) for r in tb["rows"] if r["account_type"] == "EXPENSE"
    )
    net_income = total_revenue - total_expenses
    return service._build_income_statement(tb, net_income)


@router.get("/balance-sheet/{fiscal_period_id}")
def get_balance_sheet(fiscal_period_id: int, db: Session = Depends(get_db)):
    """
    Get the Balance Sheet for a closed period (from snapshot) or live preview.
    """
    closed_run = (
        db.query(ClosingRun)
        .filter(
            ClosingRun.fiscal_period_id == fiscal_period_id,
            ClosingRun.status == ClosingStatus.COMPLETED,
        )
        .order_by(ClosingRun.completed_at.desc())
        .first()
    )
    if closed_run and closed_run.balance_sheet:
        return closed_run.balance_sheet

    service = ClosingService(db)
    tb = service.generate_trial_balance(fiscal_period_id)
    from decimal import Decimal
    total_revenue = sum(Decimal(str(r["balance"])) for r in tb["rows"] if r["account_type"] == "REVENUE")
    total_expenses = sum(Decimal(str(abs(r["balance"]))) for r in tb["rows"] if r["account_type"] == "EXPENSE")
    net_income = total_revenue - total_expenses
    return service._build_balance_sheet(tb, net_income)


@router.get("/audit-trail/{fiscal_period_id}")
def get_audit_trail(
    fiscal_period_id: int,
    entry_type: str = Query(None, description="Filter by entry type (CLOSING, ADJUSTING, REGULAR)"),
    db: Session = Depends(get_db),
):
    """Get all journal entries for a period — useful as an audit trail."""
    from app.models.journal_entry import JournalEntry, EntryType
    from app.schemas.journal_entry import JournalEntryResponse

    query = db.query(JournalEntry).filter(JournalEntry.fiscal_period_id == fiscal_period_id)
    if entry_type:
        query = query.filter(JournalEntry.entry_type == entry_type)
    entries = query.order_by(JournalEntry.entry_date, JournalEntry.id).all()
    return [JournalEntryResponse.model_validate(e) for e in entries]
