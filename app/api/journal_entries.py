from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.journal_entry import JournalEntry, JournalEntryLine
from app.models.fiscal_period import FiscalPeriod, PeriodStatus
from app.schemas.journal_entry import JournalEntryCreate, JournalEntryUpdate, JournalEntryResponse
from app.core.exceptions import (
    JournalEntryNotFoundException,
    FiscalPeriodNotFoundException,
    PeriodAlreadyClosedException,
)

router = APIRouter()


def _generate_entry_number(db: Session) -> str:
    """Generate sequential journal entry number like JE-2024-00001."""
    count = db.query(JournalEntry).count()
    year = datetime.utcnow().year
    return f"JE-{year}-{str(count + 1).zfill(5)}"


@router.get("/", response_model=List[JournalEntryResponse])
def list_journal_entries(
    fiscal_period_id: Optional[int] = Query(None),
    is_posted: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List journal entries with optional filters."""
    query = db.query(JournalEntry)
    if fiscal_period_id:
        query = query.filter(JournalEntry.fiscal_period_id == fiscal_period_id)
    if is_posted is not None:
        query = query.filter(JournalEntry.is_posted == is_posted)
    return query.order_by(JournalEntry.entry_date.desc(), JournalEntry.id.desc()).offset(skip).limit(limit).all()


@router.post("/", response_model=JournalEntryResponse, status_code=201)
def create_journal_entry(entry_in: JournalEntryCreate, db: Session = Depends(get_db)):
    """Create a new journal entry (unposted by default)."""
    # Validate fiscal period
    period = db.query(FiscalPeriod).filter(FiscalPeriod.id == entry_in.fiscal_period_id).first()
    if not period:
        raise FiscalPeriodNotFoundException(entry_in.fiscal_period_id)
    if period.is_closed:
        raise PeriodAlreadyClosedException(entry_in.fiscal_period_id)

    entry_data = entry_in.model_dump(exclude={"lines"})
    entry_data["entry_number"] = _generate_entry_number(db)
    entry = JournalEntry(**entry_data)
    db.add(entry)
    db.flush()

    for line_data in entry_in.lines:
        line = JournalEntryLine(journal_entry_id=entry.id, **line_data.model_dump())
        db.add(line)

    db.commit()
    db.refresh(entry)
    return entry


@router.get("/{entry_id}", response_model=JournalEntryResponse)
def get_journal_entry(entry_id: int, db: Session = Depends(get_db)):
    """Get a journal entry by ID."""
    entry = db.query(JournalEntry).filter(JournalEntry.id == entry_id).first()
    if not entry:
        raise JournalEntryNotFoundException(entry_id)
    return entry


@router.post("/{entry_id}/post", response_model=JournalEntryResponse)
def post_journal_entry(
    entry_id: int,
    posted_by: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Post a journal entry to make it official."""
    entry = db.query(JournalEntry).filter(JournalEntry.id == entry_id).first()
    if not entry:
        raise JournalEntryNotFoundException(entry_id)
    entry.is_posted = True
    entry.posted_at = datetime.utcnow()
    entry.posted_by = posted_by
    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/{entry_id}", status_code=204)
def delete_journal_entry(entry_id: int, db: Session = Depends(get_db)):
    """Delete an unposted journal entry."""
    from fastapi import HTTPException
    entry = db.query(JournalEntry).filter(JournalEntry.id == entry_id).first()
    if not entry:
        raise JournalEntryNotFoundException(entry_id)
    if entry.is_posted:
        raise HTTPException(status_code=400, detail="Cannot delete a posted journal entry")
    db.delete(entry)
    db.commit()
