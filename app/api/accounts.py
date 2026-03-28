from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.account import Account, AccountType
from app.schemas.account import AccountCreate, AccountUpdate, AccountResponse
from app.core.exceptions import AccountNotFoundException

router = APIRouter()


@router.get("/", response_model=List[AccountResponse])
def list_accounts(
    account_type: Optional[AccountType] = Query(None, description="Filter by account type"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List all accounts with optional filters."""
    query = db.query(Account)
    if account_type:
        query = query.filter(Account.account_type == account_type)
    if is_active is not None:
        query = query.filter(Account.is_active == is_active)
    return query.order_by(Account.code).offset(skip).limit(limit).all()


@router.post("/", response_model=AccountResponse, status_code=201)
def create_account(account_in: AccountCreate, db: Session = Depends(get_db)):
    """Create a new account."""
    account = Account(**account_in.model_dump())
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


@router.get("/{account_id}", response_model=AccountResponse)
def get_account(account_id: int, db: Session = Depends(get_db)):
    """Get a single account by ID."""
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise AccountNotFoundException(account_id)
    return account


@router.patch("/{account_id}", response_model=AccountResponse)
def update_account(account_id: int, account_in: AccountUpdate, db: Session = Depends(get_db)):
    """Update an account."""
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise AccountNotFoundException(account_id)
    for field, value in account_in.model_dump(exclude_unset=True).items():
        setattr(account, field, value)
    db.commit()
    db.refresh(account)
    return account


@router.delete("/{account_id}", status_code=204)
def deactivate_account(account_id: int, db: Session = Depends(get_db)):
    """Deactivate an account (soft delete)."""
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise AccountNotFoundException(account_id)
    account.is_active = False
    db.commit()
