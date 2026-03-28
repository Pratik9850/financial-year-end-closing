from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.api.router import api_router

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## Financial Year-End Closing System

A complete accounting system for managing the year-end close process.

### Features
- **Chart of Accounts** — Manage assets, liabilities, equity, revenue, and expense accounts
- **Journal Entries** — Create, post, and manage double-entry bookkeeping records
- **Fiscal Periods** — Define and manage fiscal years
- **Year-End Closing** — Automated closing entries with full audit trail
- **Financial Reports** — Trial balance, income statement, and balance sheet

### Year-End Close Process
1. Create and post all journal entries for the period
2. Review the trial balance (`GET /closing/trial-balance/{period_id}`)
3. Optionally dry-run the close (`POST /closing/initiate` with `dry_run=true`)
4. Execute the close (`POST /closing/initiate`)
5. Review the generated income statement and balance sheet
    """,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["Health"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "status": "running",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}
