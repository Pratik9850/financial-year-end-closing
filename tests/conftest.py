import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base, get_db
from app.main import app

# Use SQLite for testing (no PostgreSQL required)
SQLALCHEMY_TEST_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def sample_accounts(client):
    """Create a basic chart of accounts for testing."""
    accounts = [
        {"code": "1000", "name": "Cash", "account_type": "ASSET", "normal_balance": "DEBIT"},
        {"code": "3900", "name": "Retained Earnings", "account_type": "EQUITY", "normal_balance": "CREDIT"},
        {"code": "3800", "name": "Income Summary", "account_type": "EQUITY", "normal_balance": "CREDIT"},
        {"code": "4000", "name": "Sales Revenue", "account_type": "REVENUE", "normal_balance": "CREDIT"},
        {"code": "5000", "name": "Salaries Expense", "account_type": "EXPENSE", "normal_balance": "DEBIT"},
    ]
    created = []
    for acct in accounts:
        resp = client.post("/api/v1/accounts/", json=acct)
        assert resp.status_code == 201
        created.append(resp.json())
    return {a["code"]: a for a in created}


@pytest.fixture
def sample_fiscal_period(client):
    """Create a sample open fiscal period."""
    resp = client.post("/api/v1/fiscal-periods/", json={
        "name": "FY 2024",
        "fiscal_year": 2024,
        "start_date": "2024-01-01",
        "end_date": "2024-12-31",
    })
    assert resp.status_code == 201
    return resp.json()
