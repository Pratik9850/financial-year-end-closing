from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.fiscal_period import FiscalPeriod, PeriodStatus
from app.schemas.fiscal_period import FiscalPeriodCreate, FiscalPeriodUpdate, FiscalPeriodResponse
from app.core.exceptions import FiscalPeriodNotFoundException

router = APIRouter()


@router.get("/", response_model=List[FiscalPeriodResponse])
def list_fiscal_periods(
    status: Optional[PeriodStatus] = Query(None),
    fiscal_year: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    """List fiscal periods."""
    query = db.query(FiscalPeriod)
    if status:
        query = query.filter(FiscalPeriod.status == status)
    if fiscal_year:
        query = query.filter(FiscalPeriod.fiscal_year == fiscal_year)
    return query.order_by(FiscalPeriod.start_date.desc()).all()


@router.post("/", response_model=FiscalPeriodResponse, status_code=201)
def create_fiscal_period(period_in: FiscalPeriodCreate, db: Session = Depends(get_db)):
    """Create a new fiscal period."""
    period = FiscalPeriod(**period_in.model_dump())
    db.add(period)
    db.commit()
    db.refresh(period)
    return period


@router.get("/{period_id}", response_model=FiscalPeriodResponse)
def get_fiscal_period(period_id: int, db: Session = Depends(get_db)):
    """Get a fiscal period by ID."""
    period = db.query(FiscalPeriod).filter(FiscalPeriod.id == period_id).first()
    if not period:
        raise FiscalPeriodNotFoundException(period_id)
    return period


@router.patch("/{period_id}", response_model=FiscalPeriodResponse)
def update_fiscal_period(
    period_id: int, period_in: FiscalPeriodUpdate, db: Session = Depends(get_db)
):
    """Update a fiscal period's notes/name."""
    period = db.query(FiscalPeriod).filter(FiscalPeriod.id == period_id).first()
    if not period:
        raise FiscalPeriodNotFoundException(period_id)
    for field, value in period_in.model_dump(exclude_unset=True).items():
        setattr(period, field, value)
    db.commit()
    db.refresh(period)
    return period
