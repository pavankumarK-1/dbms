import uuid
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
from fastapi import status


def helper_create_customer_and_account(client, initial_deposit: str = "10000.00"):
    """Helper to create a fresh customer and active account for test isolation."""
    uid = uuid.uuid4().hex[:6]
    cust_res = client.post(
        "/api/v1/customers/",
        json={
            "full_name": f"Transaction User {uid}",
            "email": f"tx_{uid}@bankcore.internal",
            "phone": f"91{uuid.uuid4().int % 100000000:08d}",
            "street_address": "99 Banking Plaza",
            "postal_code": "560001",
            "city": "Bengaluru",
            "state": "Karnataka",
            "date_of_birth": "1996-03-14",
        },
    )
    customer_id = cust_res.json()["customer_id"]

    acc_res = client.post(
        "/api/v1/accounts/",
        json={
            "customer_id": customer_id,
            "account_type": "CHECKING",
            "initial_deposit": initial_deposit,
            "currency": "INR",
        },
    )
    return customer_id, acc_res.json()["account_id"]


def test_deposit_and_withdrawal_atomicity(client):
    """Test deposit, withdrawal, and ledger snapshot accuracy."""
    _, acc_id = helper_create_customer_and_account(client, "5000.00")

    # 1. Deposit 2500.00
    dep_res = client.post(
        "/api/v1/transactions/deposit",
        json={"account_id": acc_id, "amount": "2500.00", "description": "Branch cash deposit"},
    )
    assert dep_res.status_code == status.HTTP_201_CREATED
    assert dep_res.json()["balance_after"] == "7500.00"

    # 2. Withdraw 1500.00
    wth_res = client.post(
        "/api/v1/transactions/withdraw",
        json={"account_id": acc_id, "amount": "1500.00", "description": "ATM cash withdrawal"},
    )
    assert wth_res.status_code == status.HTTP_200_OK
    assert wth_res.json()["balance_after"] == "6000.00"

    # 3. Verify balance endpoint
    bal_res = client.get(f"/api/v1/accounts/{acc_id}/balance")
    assert bal_res.json()["balance"] == "6000.00"


def test_withdrawal_insufficient_funds_rollback(client):
    """Test withdrawal rejection and zero balance deduction on insufficient funds."""
    _, acc_id = helper_create_customer_and_account(client, "1000.00")

    # Attempt to withdraw 5000.00
    wth_res = client.post(
        "/api/v1/transactions/withdraw",
        json={"account_id": acc_id, "amount": "5000.00", "description": "Excessive ATM withdrawal"},
    )
    assert wth_res.status_code == status.HTTP_400_BAD_REQUEST
    assert "Insufficient balance" in wth_res.json()["detail"]

    # Balance must remain exactly 1000.00
    bal_res = client.get(f"/api/v1/accounts/{acc_id}/balance")
    assert bal_res.json()["balance"] == "1000.00"


def test_atomic_inter_account_transfer(client):
    """Test atomic double-entry fund transfer between two accounts."""
    _, acc_a = helper_create_customer_and_account(client, "10000.00")
    _, acc_b = helper_create_customer_and_account(client, "2000.00")

    idempotency_key = f"key-test-{uuid.uuid4().hex}"

    trf_res = client.post(
        "/api/v1/transactions/transfer",
        json={
            "source_account_id": acc_a,
            "destination_account_id": acc_b,
            "amount": "3500.00",
            "description": "Invoice Settlement",
            "idempotency_key": idempotency_key,
        },
    )
    assert trf_res.status_code == status.HTTP_200_OK
    trf_data = trf_res.json()
    assert trf_data["status"] == "COMPLETED"
    assert trf_data["amount"] == "3500.00"

    # Verify Source balance: 10000 - 3500 = 6500
    bal_a = client.get(f"/api/v1/accounts/{acc_a}/balance").json()
    assert bal_a["balance"] == "6500.00"

    # Verify Destination balance: 2000 + 3500 = 5500
    bal_b = client.get(f"/api/v1/accounts/{acc_b}/balance").json()
    assert bal_b["balance"] == "5500.00"

    # Verify Ledger Entries for Account A (Debit)
    history_a = client.get(f"/api/v1/transactions/?account_id={acc_a}&transaction_type=TRANSFER_DEBIT").json()
    assert history_a["total"] == 1
    assert history_a["items"][0]["amount"] == "3500.00"
    assert history_a["items"][0]["balance_after"] == "6500.00"

    # Verify Ledger Entries for Account B (Credit)
    history_b = client.get(f"/api/v1/transactions/?account_id={acc_b}&transaction_type=TRANSFER_CREDIT").json()
    assert history_b["total"] == 1
    assert history_b["items"][0]["amount"] == "3500.00"
    assert history_b["items"][0]["balance_after"] == "5500.00"


def test_transfer_idempotency_protection(client):
    """Test that repeating the identical transfer request does not duplicate payments."""
    _, acc_a = helper_create_customer_and_account(client, "8000.00")
    _, acc_b = helper_create_customer_and_account(client, "1000.00")

    idempotency_key = f"idemp-key-{uuid.uuid4().hex}"
    payload = {
        "source_account_id": acc_a,
        "destination_account_id": acc_b,
        "amount": "2000.00",
        "description": "Idempotent payment test",
        "idempotency_key": idempotency_key,
    }

    # First submission
    resp1 = client.post("/api/v1/transactions/transfer", json=payload)
    assert resp1.status_code == status.HTTP_200_OK
    ref1 = resp1.json()["reference_number"]

    # Second submission (simulating duplicate click or network retry)
    resp2 = client.post("/api/v1/transactions/transfer", json=payload)
    assert resp2.status_code == status.HTTP_200_OK
    ref2 = resp2.json()["reference_number"]

    # References must match
    assert ref1 == ref2

    # Account balances must only reflect ONE transfer of 2000.00!
    bal_a = client.get(f"/api/v1/accounts/{acc_a}/balance").json()
    bal_b = client.get(f"/api/v1/accounts/{acc_b}/balance").json()
    assert bal_a["balance"] == "6000.00"  # 8000 - 2000
    assert bal_b["balance"] == "3000.00"  # 1000 + 2000


def test_concurrent_withdrawals_row_locking(client):
    """
    Test 10 concurrent withdrawals of 500.00 on an account with 6000.00.
    Proves that pessimistic row locking (SELECT ... FOR UPDATE) eliminates race conditions
    and guarantees the exact final balance of 1000.00.
    """
    _, acc_id = helper_create_customer_and_account(client, "6000.00")

    def execute_withdrawal(amount_str: str):
        return client.post(
            "/api/v1/transactions/withdraw",
            json={"account_id": acc_id, "amount": amount_str, "description": "Concurrent debit test"},
        )

    # Launch 10 simultaneous threads
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(execute_withdrawal, "500.00") for _ in range(10)]
        results = [f.result() for f in futures]

    # Verify all 10 requests succeeded
    for r in results:
        assert r.status_code == status.HTTP_200_OK

    # Balance must be exactly: 6000 - (10 * 500) = 1000.00
    final_bal = client.get(f"/api/v1/accounts/{acc_id}/balance").json()
    assert final_bal["balance"] == "1000.00"


def test_concurrent_bidirectional_transfers_no_deadlock(client):
    """
    Simultaneous mutual transfers:
    Thread A: transfers 500 from Acc1 to Acc2.
    Thread B: transfers 500 from Acc2 to Acc1.
    With deterministic UUID sorting, both lock in the same order, preventing deadlock.
    """
    _, acc1 = helper_create_customer_and_account(client, "5000.00")
    _, acc2 = helper_create_customer_and_account(client, "5000.00")

    def transfer_a_to_b():
        return client.post(
            "/api/v1/transactions/transfer",
            json={
                "source_account_id": acc1,
                "destination_account_id": acc2,
                "amount": "500.00",
                "description": "Mutual transfer 1->2",
                "idempotency_key": f"deadlock-1-{uuid.uuid4().hex}",
            },
        )

    def transfer_b_to_a():
        return client.post(
            "/api/v1/transactions/transfer",
            json={
                "source_account_id": acc2,
                "destination_account_id": acc1,
                "amount": "500.00",
                "description": "Mutual transfer 2->1",
                "idempotency_key": f"deadlock-2-{uuid.uuid4().hex}",
            },
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        f1 = executor.submit(transfer_a_to_b)
        f2 = executor.submit(transfer_b_to_a)
        res1 = f1.result()
        res2 = f2.result()

    assert res1.status_code == status.HTTP_200_OK
    assert res2.status_code == status.HTTP_200_OK

    # Both balances should be 5000.00 (5000 - 500 + 500)
    bal1 = client.get(f"/api/v1/accounts/{acc1}/balance").json()["balance"]
    bal2 = client.get(f"/api/v1/accounts/{acc2}/balance").json()["balance"]
    assert bal1 == "5000.00"
    assert bal2 == "5000.00"


def test_loan_lifecycle_and_disbursement(client):
    """Test loan application, EMI estimation, approval, and automatic account disbursement."""
    cust_id, acc_id = helper_create_customer_and_account(client, "1000.00")

    # 1. Apply for HOME Loan of 200000.00 for 60 months
    loan_payload = {
        "customer_id": cust_id,
        "account_id": acc_id,
        "loan_type": "HOME",
        "principal_amount": "200000.00",
        "term_months": 60,
    }
    loan_res = client.post("/api/v1/loans/", json=loan_payload)
    assert loan_res.status_code == status.HTTP_201_CREATED
    loan_data = loan_res.json()
    loan_id = loan_data["loan_id"]
    assert loan_data["status"] == "APPLIED"
    assert loan_data["interest_rate"] == "8.50"
    assert float(loan_data["monthly_installment_estimate"]) > 0

    # 2. Evaluate & Disburse Loan
    eval_res = client.patch(
        f"/api/v1/loans/{loan_id}/evaluate",
        json={"status": "DISBURSED"},
    )
    assert eval_res.status_code == status.HTTP_200_OK
    assert eval_res.json()["status"] == "DISBURSED"

    # 3. Check customer account received disbursement funds: 1000 + 200000 = 201000.00
    bal_res = client.get(f"/api/v1/accounts/{acc_id}/balance").json()
    assert bal_res["balance"] == "201000.00"


def test_executive_dashboard_metrics(client):
    """Test real-time dashboard liquidity aggregation endpoint."""
    resp = client.get("/api/v1/dashboard/metrics")
    assert resp.status_code == status.HTTP_200_OK
    data = resp.json()
    assert data["total_customers"] > 0
    assert data["total_accounts"] > 0
    assert Decimal(str(data["total_deposit_volume"])) > 0
    assert isinstance(data["recent_transactions"], list)
