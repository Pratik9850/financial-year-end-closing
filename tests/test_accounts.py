"""Tests for the Chart of Accounts endpoints."""
import pytest


def test_create_account(client):
    resp = client.post("/api/v1/accounts/", json={
        "code": "1001",
        "name": "Bank Account",
        "account_type": "ASSET",
        "normal_balance": "DEBIT",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["code"] == "1001"
    assert data["account_type"] == "ASSET"
    assert data["is_active"] is True


def test_create_duplicate_account_code_fails(client):
    client.post("/api/v1/accounts/", json={
        "code": "1001", "name": "Cash", "account_type": "ASSET", "normal_balance": "DEBIT"
    })
    resp = client.post("/api/v1/accounts/", json={
        "code": "1001", "name": "Duplicate", "account_type": "ASSET", "normal_balance": "DEBIT"
    })
    assert resp.status_code == 500  # DB constraint violation


def test_list_accounts(client, sample_accounts):
    resp = client.get("/api/v1/accounts/")
    assert resp.status_code == 200
    assert len(resp.json()) >= 5


def test_list_accounts_filter_by_type(client, sample_accounts):
    resp = client.get("/api/v1/accounts/?account_type=REVENUE")
    assert resp.status_code == 200
    accounts = resp.json()
    assert all(a["account_type"] == "REVENUE" for a in accounts)


def test_get_account_by_id(client, sample_accounts):
    acct_id = sample_accounts["1000"]["id"]
    resp = client.get(f"/api/v1/accounts/{acct_id}")
    assert resp.status_code == 200
    assert resp.json()["code"] == "1000"


def test_get_nonexistent_account(client):
    resp = client.get("/api/v1/accounts/99999")
    assert resp.status_code == 404


def test_update_account(client, sample_accounts):
    acct_id = sample_accounts["1000"]["id"]
    resp = client.patch(f"/api/v1/accounts/{acct_id}", json={"name": "Updated Cash"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Updated Cash"


def test_deactivate_account(client, sample_accounts):
    acct_id = sample_accounts["1000"]["id"]
    resp = client.delete(f"/api/v1/accounts/{acct_id}")
    assert resp.status_code == 204

    # Verify deactivated
    resp = client.get(f"/api/v1/accounts/{acct_id}")
    assert resp.json()["is_active"] is False
