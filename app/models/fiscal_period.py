import enum
from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, Enum, Text
from sqlalchemy.orm import relationship
from app.database import Base


class PeriodStatus(str, enum.Enum):
    OPEN = "OPEN"
    CLOSING = "CLOSING"      # Closing process in progress
    CLOSED = "CLOSED"        # Fully closed
    ARCHIVED = "ARCHIVED"    # Read-only historical record


class FiscalPeriod(Base):
    __tablename__ = "fiscal_periods"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)        # e.g. "FY 2024"
    fiscal_year = Column(Integer, nullable=False, index=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(Enum(PeriodStatus), default=PeriodStatus.OPEN, nullable=False)
    notes = Column(Text, nullable=True)
    closed_at = Column(DateTime, nullable=True)
    closed_by = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    journal_entries = relationship("JournalEntry", back_populates="fiscal_period")
    closing_runs = relationship("ClosingRun", back_populates="fiscal_period")

    def __repr__(self):
        return f"<FiscalPeriod {self.name} ({self.status})>"

    @property
    def is_open(self) -> bool:
        return self.status == PeriodStatus.OPEN

    @property
    def is_closed(self) -> bool:
        return self.status in (PeriodStatus.CLOSED, PeriodStatus.ARCHIVED)
