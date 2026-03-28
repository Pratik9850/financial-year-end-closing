import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum, Numeric, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base


class AccountType(str, enum.Enum):
    ASSET = "ASSET"
    LIABILITY = "LIABILITY"
    EQUITY = "EQUITY"
    REVENUE = "REVENUE"
    EXPENSE = "EXPENSE"


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    account_type = Column(Enum(AccountType), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_system = Column(Boolean, default=False, nullable=False)  # system accounts (retained earnings, income summary)
    parent_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    normal_balance = Column(String(10), nullable=False)  # "DEBIT" or "CREDIT"
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    parent = relationship("Account", remote_side=[id], backref="children")
    journal_entry_lines = relationship("JournalEntryLine", back_populates="account")

    def __repr__(self):
        return f"<Account {self.code}: {self.name} ({self.account_type})>"

    @property
    def is_temporary(self) -> bool:
        """Revenue and Expense accounts are temporary — closed at year-end."""
        return self.account_type in (AccountType.REVENUE, AccountType.EXPENSE)

    @property
    def is_permanent(self) -> bool:
        """Asset, Liability, and Equity accounts are permanent."""
        return self.account_type in (AccountType.ASSET, AccountType.LIABILITY, AccountType.EQUITY)
