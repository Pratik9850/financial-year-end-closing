from fastapi import APIRouter
from app.api import accounts, fiscal_periods, journal_entries, closing, reports

api_router = APIRouter()

api_router.include_router(accounts.router, prefix="/accounts", tags=["Accounts"])
api_router.include_router(fiscal_periods.router, prefix="/fiscal-periods", tags=["Fiscal Periods"])
api_router.include_router(journal_entries.router, prefix="/journal-entries", tags=["Journal Entries"])
api_router.include_router(closing.router, prefix="/closing", tags=["Year-End Closing"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
