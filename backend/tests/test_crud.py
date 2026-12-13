import uuid
import datetime
from decimal import Decimal
from fastapi import status


def test_system_health(client):
    """Test root and database health check endpoints."""
    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"]["status"] == "connected"
    assert data["database"]["database"] == "banking_management_db"


def test_customer_registration_success(client):
    """Test successful customer onboarding with valid KYC and age >= 18."""
    uid = uuid.uuid4().hex[:6]
    payload = {
        "full_name": f"Alice Placement {uid}",
        "email": f"alice_{uid}@bankcore.internal",
        "phone": f"98{uuid.uuid4().int % 100000000:08d}",
        "street_address": "100 Innovation Park, Tech Zone",
        "postal_code": "560100",
        "city": "Bengaluru",
        "state": "Karnataka",
        "date_of_birth": "2000-01-15",
    }
    response = client.post("/api/v1/customers/", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["full_name"] == payload["full_name"]
    assert data["email"] == payload["email"]
    assert data["kyc_status"] == "PENDING"
    assert "customer_id" in data
    assert data["locality"]["city"] == "Bengaluru"


def test_customer_age_gate_rejection(client):
    """Test rejection when applicant is under 18 years old."""
    uid = uuid.uuid4().hex[:6]
    today = datetime.date.today()
    # 16 years ago
    underage_dob = f"{today.year - 16}-05-10"

    payload = {
        "full_name": f"Minor Applicant {uid}",
        "email": f"minor_{uid}@bankcore.internal",
        "phone": f"97{uuid.uuid4().int % 100000000:08d}",
        "street_address": "12 High School Road",
        "postal_code": "560001",
        "city": "Bengaluru",
        "state": "Karnataka",
        "date_of_birth": underage_dob,
    }
    response = client.post("/api/v1/customers/", json=payload)
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "at least 18 years old" in response.json()["detail"]


def test_customer_duplicate_email_conflict(client):
    """Test duplicate email rejection (409 Conflict)."""
    uid = uuid.uuid4().hex[:6]
    email = f"duplicate_{uid}@bankcore.internal"
    payload = {
        "full_name": f"User One {uid}",
        "email": email,
        "phone": f"96{uuid.uuid4().int % 100000000:08d}",
        "street_address": "45 MG Road",
        "postal_code": "560001",
        "city": "Bengaluru",
        "state": "Karnataka",
        "date_of_birth": "1995-04-20",
    }
    resp1 = client.post("/api/v1/customers/", json=payload)
    assert resp1.status_code == status.HTTP_201_CREATED

    # Attempt second registration with same email
    payload2 = payload.copy()
    payload2["phone"] = f"95{uuid.uuid4().int % 100000000:08d}"
    payload2["full_name"] = "Different Name"
    resp2 = client.post("/api/v1/customers/", json=payload2)
    assert resp2.status_code == status.HTTP_409_CONFLICT
    assert "already registered" in resp2.json()["detail"]


def test_customer_search_and_pagination(client):
    """Test search filter and pagination response format."""
    response = client.get("/api/v1/customers/?page=1&size=5")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "size" in data
    assert data["page"] == 1
    assert data["size"] == 5


def test_account_opening_and_balance_check(client):
    """Test opening a savings account with initial deposit and querying balance."""
    # 1. Register customer
    uid = uuid.uuid4().hex[:6]
    cust_payload = {
        "full_name": f"Account Holder {uid}",
        "email": f"holder_{uid}@bankcore.internal",
        "phone": f"94{uuid.uuid4().int % 100000000:08d}",
        "street_address": "77 Cyber Boulevard",
        "postal_code": "560066",
        "city": "Bengaluru",
        "state": "Karnataka",
        "date_of_birth": "1998-08-12",
    }
    cust_res = client.post("/api/v1/customers/", json=cust_payload)
    customer_id = cust_res.json()["customer_id"]

    # 2. Open Account with 7500.00 initial deposit
    acc_payload = {
        "customer_id": customer_id,
        "account_type": "SAVINGS",
        "initial_deposit": "7500.00",
        "currency": "INR",
    }
    acc_res = client.post("/api/v1/accounts/", json=acc_payload)
    assert acc_res.status_code == status.HTTP_201_CREATED
    acc_data = acc_res.json()
    account_id = acc_data["account_id"]
    assert acc_data["balance"] == "7500.00"
    assert acc_data["status"] == "ACTIVE"
    assert len(acc_data["account_number"]) == 12

    # 3. Check balance endpoint
    bal_res = client.get(f"/api/v1/accounts/{account_id}/balance")
    assert bal_res.status_code == status.HTTP_200_OK
    assert bal_res.json()["balance"] == "7500.00"

    # 4. Check account details with holder info
    detail_res = client.get(f"/api/v1/accounts/{account_id}")
    assert detail_res.status_code == status.HTTP_200_OK
    detail_data = detail_res.json()
    assert len(detail_data["holders"]) == 1
    assert detail_data["holders"][0]["customer_id"] == customer_id
    assert detail_data["holders"][0]["is_primary"] is True


def test_account_cannot_close_with_positive_balance(client):
    """Test that closing an account with active positive balance is blocked."""
    uid = uuid.uuid4().hex[:6]
    cust_res = client.post(
        "/api/v1/customers/",
        json={
            "full_name": f"Closure Test {uid}",
            "email": f"closure_{uid}@bankcore.internal",
            "phone": f"93{uuid.uuid4().int % 100000000:08d}",
            "street_address": "50 Banker Lane",
            "postal_code": "560001",
            "city": "Bengaluru",
            "state": "Karnataka",
            "date_of_birth": "1992-11-05",
        },
    )
    customer_id = cust_res.json()["customer_id"]

    acc_res = client.post(
        "/api/v1/accounts/",
        json={
            "customer_id": customer_id,
            "account_type": "CHECKING",
            "initial_deposit": "2000.00",
            "currency": "INR",
        },
    )
    account_id = acc_res.json()["account_id"]

    # Attempt to set status to CLOSED
    patch_res = client.patch(
        f"/api/v1/accounts/{account_id}/status",
        json={"status": "CLOSED"},
    )
    assert patch_res.status_code == status.HTTP_400_BAD_REQUEST
    assert "positive balance" in patch_res.json()["detail"]


def test_customer_cannot_be_deleted_with_active_account(client):
    """Test that deleting a customer who owns an open account is prevented."""
    uid = uuid.uuid4().hex[:6]
    cust_res = client.post(
        "/api/v1/customers/",
        json={
            "full_name": f"Delete Guard {uid}",
            "email": f"delguard_{uid}@bankcore.internal",
            "phone": f"92{uuid.uuid4().int % 100000000:08d}",
            "street_address": "88 Security Street",
            "postal_code": "560001",
            "city": "Bengaluru",
            "state": "Karnataka",
            "date_of_birth": "1994-06-25",
        },
    )
    customer_id = cust_res.json()["customer_id"]

    # Open account for customer
    client.post(
        "/api/v1/accounts/",
        json={
            "customer_id": customer_id,
            "account_type": "SAVINGS",
            "initial_deposit": "100.00",
            "currency": "INR",
        },
    )

    # Attempt to delete customer
    del_res = client.delete(f"/api/v1/customers/{customer_id}")
    assert del_res.status_code == status.HTTP_400_BAD_REQUEST
    assert "Cannot delete customer with active linked bank accounts" in del_res.json()["detail"]
