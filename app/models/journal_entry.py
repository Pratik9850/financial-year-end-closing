import enum
from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, Enum, Numeric, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database import Base


class EntryType(str, enum.Enum):
    REGULAR = "REGULAR"
    ADJUSTING = "ADJUSTING"
    CLOSING = "CLOSING"         # Auto-generated closing entries
    REVERSING = "REVERSING"


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id = Column(Integer, primary_key=True, index=True)
    entry_number = Column(String(50), unique=True, nullable=False, index=True)
    fiscal_period_id = Column(Integer, ForeignKey("fiscal_periods.id"), nullable=False)
    entry_date = Column(Date, nullable=False)
    entry_type = Column(Enum(EntryType), default=EntryType.REGULAR, nullable=False)
    description = Column(Text, nullable=False)
    reference = Column(String(100), nullable=True)    # Invoice no, PO no, etc.
    is_posted = Column(Boolean, default=False, nullable=False)
    posted_at = Column(DateTime, nullable=True)
    posted_by = Column(String(255), nullable=True)
    created_by = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    fiscal_period = relationship("FiscalPeriod", back_populates="journal_entries")
    lines = relationship("JournalEntryLine", back_populates="journal_entry", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<JournalEntry {self.entry_number}: {self.description}>"

    @property
    def total_debits(self) -> float:
        return sum(line.debit_amount or 0 for line in self.lines)

    @property
    def total_credits(self) -> float:
        return sum(line.credit_amount or 0 for line in self.lines)

    @property
    def is_balanced(self) -> bool:
        return abs(self.total_debits - self.total_credits) < 0.01


class JournalEntryLine(Base):
    __tablename__ = "journal_entry_lines"

    id = Column(Integer, primary_key=True, index=True)
    journal_entry_id = Column(Integer, ForeignKey("journal_entries.id"), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    debit_amount = Column(Numeric(18, 2), default=0.00, nullable=False)
    credit_amount = Column(Numeric(18, 2), default=0.00, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    journal_entry = relationship("JournalEntry", back_populates="lines")
    account = relationship("Account", back_populates="journal_entry_lines")

    def __repr__(self):
        return f"<JournalEntryLine account={self.account_id} DR={self.debit_amount} CR={self.credit_amount}>"
