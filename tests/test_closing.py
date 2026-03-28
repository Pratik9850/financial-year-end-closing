"""Tests for the Year-End Closing process."""
import pytest


def _post_entry(client, period_id, accounts, debit_code, credit_code, amount):
    """Helper: create and post a journal entry."""
    create_resp = client.post("/api/v1/journal-entries/", json={
        "fiscal_period_id": period_id,
        "entry_date": "2024-12-31",
        "description": f"Test entry: {debit_code} DR / {credit_code} CR",
        "lines": [
            {"account_id": accounts[debit_code]["id"], "debit_amount": amount, "credit_amount": 0},
            {"account_id": accounts[credit_code]["id"], "debit_amount": 0, "credit_amount": amount},
        ],
    })
    assert create_resp.status_code == 201
    entry_id = create_resp.json()["id"]
    post_resp = client.post(f"/api/v1/journal-entries/{entry_id}/post")
    assert post_resp.status_code == 200
    return create_resp.json()


def test_trial_balance(client, sample_accounts, sample_fiscal_period):
    period_id = sample_fiscal_period["id"]
    # Post revenue entry: Cash DR 10000, Revenue CR 10000
    _post_entry(client, period_id, sample_accounts, "1000", "4000", 10000)
    # Post expense entry: Expense DR 3000, Cash CR 3000
    _post_entry(client, period_id, sample_accounts, "5000", "1000", 3000)

    resp = client.get(f"/api/v1/closing/trial-balance/{period_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["totals"]["is_balanced"] is True
    assert len(data["rows"]) > 0


def test_year_end_close_dry_run(client, sample_accounts, sample_fiscal_period):
    period_id = sample_fiscal_period["id"]
    _post_entry(client, period_id, sample_accounts, "1000", "4000", 50000)
    _post_entry(client, period_id, sample_accounts, "5000", "1000", 20000)

    resp = client.post("/api/v1/closing/initiate", json={
        "fiscal_period_id": period_id,
        "initiated_by": "test_user",
        "dry_run": True,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "COMPLETED"
    assert data["net_income"] is not None
    assert float(data["net_income"]) == 30000.0  # Revenue - Expenses

    # Period should still be open after dry run
    period_resp = client.get(f"/api/v1/fiscal-periods/{period_id}")
    assert period_resp.json()["status"] == "OPEN"


def test_year_end_close_full(client, sample_accounts, sample_fiscal_period):
    period_id = sample_fiscal_period["id"]
    _post_entry(client, period_id, sample_accounts, "1000", "4000", 100000)
    _post_entry(client, period_id, sample_accounts, "5000", "1000", 40000)

    resp = client.post("/api/v1/closing/initiate", json={
        "fiscal_period_id": period_id,
        "initiated_by": "finance_team",
        "dry_run": False,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "COMPLETED"
    assert float(data["net_income"]) == 60000.0
    assert data["income_statement"] is not None
    assert data["balance_sheet"] is not None
    assert data["pre_closing_trial_balance"] is not None
    assert data["post_closing_trial_balance"] is not None

    # Period should now be CLOSED
    period_resp = client.get(f"/api/v1/fiscal-periods/{period_id}")
    assert period_resp.json()["status"] == "CLOSED"


def test_cannot_close_already_closed_period(client, sample_accounts, sample_fiscal_period):
    period_id = sample_fiscal_period["id"]
    _post_entry(client, period_id, sample_accounts, "1000", "4000", 1000)

    # First close
    client.post("/api/v1/closing/initiate", json={
        "fiscal_period_id": period_id, "dry_run": False
    })

    # Second close should fail
    resp = client.post("/api/v1/closing/initiate", json={
        "fiscal_period_id": period_id, "dry_run": False
    })
    assert resp.status_code == 400


def test_income_statement_report(client, sample_accounts, sample_fiscal_period):
    period_id = sample_fiscal_period["id"]
    _post_entry(client, period_id, sample_accounts, "1000", "4000", 75000)
    _post_entry(client, period_id, sample_accounts, "5000", "1000", 25000)

    resp = client.get(f"/api/v1/reports/income-statement/{period_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["revenue"]["total"] == 75000.0
    assert data["expenses"]["total"] == 25000.0
    assert data["net_income"] == 50000.0
    assert data["is_profitable"] is True
