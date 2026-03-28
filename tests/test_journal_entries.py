"""Tests for Journal Entry endpoints."""
import pytest


def test_create_balanced_journal_entry(client, sample_accounts, sample_fiscal_period):
    cash_id = sample_accounts["1000"]["id"]
    revenue_id = sample_accounts["4000"]["id"]
    period_id = sample_fiscal_period["id"]

    resp = client.post("/api/v1/journal-entries/", json={
        "fiscal_period_id": period_id,
        "entry_date": "2024-06-15",
        "description": "Record sales revenue",
        "lines": [
            {"account_id": cash_id, "debit_amount": 5000.00, "credit_amount": 0},
            {"account_id": revenue_id, "debit_amount": 0, "credit_amount": 5000.00},
        ],
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["is_posted"] is False
    assert len(data["lines"]) == 2
    assert data["entry_number"].startswith("JE-")


def test_create_unbalanced_entry_fails(client, sample_accounts, sample_fiscal_period):
    cash_id = sample_accounts["1000"]["id"]
    revenue_id = sample_accounts["4000"]["id"]

    resp = client.post("/api/v1/journal-entries/", json={
        "fiscal_period_id": sample_fiscal_period["id"],
        "entry_date": "2024-06-15",
        "description": "Unbalanced entry",
        "lines": [
            {"account_id": cash_id, "debit_amount": 5000.00, "credit_amount": 0},
            {"account_id": revenue_id, "debit_amount": 0, "credit_amount": 3000.00},  # Unbalanced!
        ],
    })
    assert resp.status_code == 422  # Validation error


def test_post_journal_entry(client, sample_accounts, sample_fiscal_period):
    cash_id = sample_accounts["1000"]["id"]
    revenue_id = sample_accounts["4000"]["id"]

    # Create entry
    create_resp = client.post("/api/v1/journal-entries/", json={
        "fiscal_period_id": sample_fiscal_period["id"],
        "entry_date": "2024-06-15",
        "description": "Test posting",
        "lines": [
            {"account_id": cash_id, "debit_amount": 1000.00, "credit_amount": 0},
            {"account_id": revenue_id, "debit_amount": 0, "credit_amount": 1000.00},
        ],
    })
    entry_id = create_resp.json()["id"]

    # Post the entry
    post_resp = client.post(f"/api/v1/journal-entries/{entry_id}/post?posted_by=testuser")
    assert post_resp.status_code == 200
    assert post_resp.json()["is_posted"] is True
    assert post_resp.json()["posted_by"] == "testuser"


def test_delete_unposted_entry(client, sample_accounts, sample_fiscal_period):
    cash_id = sample_accounts["1000"]["id"]
    revenue_id = sample_accounts["4000"]["id"]

    create_resp = client.post("/api/v1/journal-entries/", json={
        "fiscal_period_id": sample_fiscal_period["id"],
        "entry_date": "2024-06-15",
        "description": "To be deleted",
        "lines": [
            {"account_id": cash_id, "debit_amount": 500.00, "credit_amount": 0},
            {"account_id": revenue_id, "debit_amount": 0, "credit_amount": 500.00},
        ],
    })
    entry_id = create_resp.json()["id"]
    del_resp = client.delete(f"/api/v1/journal-entries/{entry_id}")
    assert del_resp.status_code == 204


def test_cannot_delete_posted_entry(client, sample_accounts, sample_fiscal_period):
    cash_id = sample_accounts["1000"]["id"]
    revenue_id = sample_accounts["4000"]["id"]

    create_resp = client.post("/api/v1/journal-entries/", json={
        "fiscal_period_id": sample_fiscal_period["id"],
        "entry_date": "2024-06-15",
        "description": "Posted entry",
        "lines": [
            {"account_id": cash_id, "debit_amount": 200.00, "credit_amount": 0},
            {"account_id": revenue_id, "debit_amount": 0, "credit_amount": 200.00},
        ],
    })
    entry_id = create_resp.json()["id"]
    client.post(f"/api/v1/journal-entries/{entry_id}/post")
    del_resp = client.delete(f"/api/v1/journal-entries/{entry_id}")
    assert del_resp.status_code == 400
