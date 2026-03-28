# 📊 Financial Year-End Closing System

A production-ready REST API for managing the **accounting year-end close process**, built with **Python + FastAPI + PostgreSQL**.

## Features

- **Chart of Accounts** — Full account hierarchy with types: Asset, Liability, Equity, Revenue, Expense
- **Double-Entry Journal Entries** — Balanced entries enforced at the API level
- **Fiscal Period Management** — Define and track fiscal years from OPEN → CLOSED
- **Automated Year-End Closing** — Generates the 3 standard closing journal entries:
  1. Close Revenue accounts → Income Summary
  2. Close Expense accounts → Income Summary
  3. Close Income Summary → Retained Earnings
- **Financial Reports** — Trial Balance, Income Statement, Balance Sheet
- **Audit Trail** — Every closing run is stored with full snapshots (pre/post trial balance, P&L, Balance Sheet)
- **Dry Run Mode** — Preview closing entries before committing
- **Seeded Chart of Accounts** — 18 default accounts ready on first migration

---

## Tech Stack

| Layer | Technology |
|---|---|
| API Framework | FastAPI 0.111 |
| ORM | SQLAlchemy 2.0 |
| Database | PostgreSQL 16 |
| Migrations | Alembic |
| Validation | Pydantic v2 |
| Testing | pytest + httpx |
| Containerization | Docker + Docker Compose |

---

## Quick Start

### Option 1: Docker Compose (Recommended)

```bash
git clone https://github.com/YOUR_USERNAME/financial-year-end-closing.git
cd financial-year-end-closing
cp .env.example .env
docker compose up --build
```

API available at: http://localhost:8000
Swagger UI: http://localhost:8000/docs

### Option 2: Local Setup

**Prerequisites:** Python 3.12+, PostgreSQL 16

```bash
# Clone and setup
git clone https://github.com/YOUR_USERNAME/financial-year-end-closing.git
cd financial-year-end-closing

# Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your database credentials

# Run migrations (this also seeds default accounts)
alembic upgrade head

# Start the API
uvicorn app.main:app --reload
```

---

## API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/accounts/` | List chart of accounts |
| `POST` | `/api/v1/accounts/` | Create account |
| `GET` | `/api/v1/fiscal-periods/` | List fiscal periods |
| `POST` | `/api/v1/fiscal-periods/` | Create fiscal period |
| `GET` | `/api/v1/journal-entries/` | List journal entries |
| `POST` | `/api/v1/journal-entries/` | Create journal entry |
| `POST` | `/api/v1/journal-entries/{id}/post` | Post a journal entry |
| `GET` | `/api/v1/closing/trial-balance/{period_id}` | Get trial balance |
| `POST` | `/api/v1/closing/initiate` | **Run year-end close** |
| `GET` | `/api/v1/reports/income-statement/{period_id}` | Income Statement |
| `GET` | `/api/v1/reports/balance-sheet/{period_id}` | Balance Sheet |
| `GET` | `/api/v1/reports/audit-trail/{period_id}` | Audit Trail |

Full interactive docs: `http://localhost:8000/docs`

---

## Year-End Closing Workflow

```
1. Create fiscal period (POST /api/v1/fiscal-periods/)
2. Post all journal entries for the year
3. Review trial balance (GET /api/v1/closing/trial-balance/{id})
4. Optional: dry-run close (POST /api/v1/closing/initiate with dry_run=true)
5. Execute close (POST /api/v1/closing/initiate with dry_run=false)
6. Review Income Statement & Balance Sheet
```

### Example: Initiate Year-End Close

```json
POST /api/v1/closing/initiate
{
  "fiscal_period_id": 1,
  "initiated_by": "finance_manager@company.com",
  "dry_run": false
}
```

Response includes:
- `pre_closing_trial_balance`
- `post_closing_trial_balance`
- `income_statement`
- `balance_sheet`
- `net_income`
- `closing_entry_ids`

---

## Default Chart of Accounts

| Code | Name | Type |
|------|------|------|
| 1000 | Cash and Cash Equivalents | ASSET |
| 1100 | Accounts Receivable | ASSET |
| 1200 | Inventory | ASSET |
| 1500 | Property, Plant & Equipment | ASSET |
| 2000 | Accounts Payable | LIABILITY |
| 2100 | Accrued Liabilities | LIABILITY |
| 2500 | Long-Term Debt | LIABILITY |
| 3000 | Common Stock | EQUITY |
| 3800 | Income Summary *(system)* | EQUITY |
| 3900 | Retained Earnings *(system)* | EQUITY |
| 4000 | Sales Revenue | REVENUE |
| 4100 | Service Revenue | REVENUE |
| 5000 | Cost of Goods Sold | EXPENSE |
| 5100 | Salaries Expense | EXPENSE |
| 5200 | Rent Expense | EXPENSE |
| 5300 | Utilities Expense | EXPENSE |
| 5400 | Depreciation Expense | EXPENSE |
| 5500 | Marketing Expense | EXPENSE |

---

## Running Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

Tests use SQLite in-memory — no PostgreSQL needed.

---

## Project Structure

```
financial-year-end-closing/
├── app/
│   ├── api/                  # FastAPI route handlers
│   │   ├── accounts.py
│   │   ├── fiscal_periods.py
│   │   ├── journal_entries.py
│   │   ├── closing.py        # Year-end closing endpoint
│   │   └── reports.py        # P&L, Balance Sheet, Audit Trail
│   ├── models/               # SQLAlchemy ORM models
│   ├── schemas/              # Pydantic request/response schemas
│   ├── services/             # Business logic
│   │   └── closing_service.py  # Core closing algorithm
│   ├── core/                 # Exceptions, shared utilities
│   ├── config.py
│   ├── database.py
│   └── main.py
├── migrations/               # Alembic migrations
│   └── versions/001_initial_schema.py
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## License

MIT
