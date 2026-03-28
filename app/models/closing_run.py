import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Enum, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.database import Base


class ClosingStatus(str, enum.Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    ROLLED_BACK = "ROLLED_BACK"


class ClosingRun(Base):
    """
    Tracks each year-end closing run with full audit trail.
    Stores the generated trial balance, P&L, and balance sheet snapshots.
    """
    __tablename__ = "closing_runs"

    id = Column(Integer, primary_key=True, index=True)
    fiscal_period_id = Column(Integer, ForeignKey("fiscal_periods.id"), nullable=False)
    status = Column(Enum(ClosingStatus), default=ClosingStatus.PENDING, nullable=False)
    initiated_by = Column(String(255), nullable=True)

    # Snapshot data (JSON)
    pre_closing_trial_balance = Column(JSON, nullable=True)
    post_closing_trial_balance = Column(JSON, nullable=True)
    income_statement = Column(JSON, nullable=True)
    balance_sheet = Column(JSON, nullable=True)

    # Closing journal entries generated
    closing_entry_ids = Column(JSON, nullable=True)   # list of JournalEntry ids

    # Net income transferred to retained earnings
    net_income = Column(String(50), nullable=True)    # stored as string to preserve precision

    # Error tracking
    error_message = Column(Text, nullable=True)

    # Timestamps
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    fiscal_period = relationship("FiscalPeriod", back_populates="closing_runs")

    def __repr__(self):
        return f"<ClosingRun period={self.fiscal_period_id} status={self.status}>"
