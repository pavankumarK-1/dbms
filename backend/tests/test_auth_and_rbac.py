import uuid
from fastapi import status


def helper_register_and_login_staff(client, role: str):
    """Helper to register staff with a specific role and acquire an access token."""
    uid = uuid.uuid4().hex[:6]
    username = f"staff_{role.lower()}_{uid}"
    password = f"P@ssword123_{uid}"

    reg_payload = {
        "full_name": f"{role.capitalize()} Officer {uid}",
        "email": f"{username}@bankcore.internal",
        "username": username,
        "password": password,
        "role": role,
    }
    reg_res = client.post("/api/v1/auth/register-staff", json=reg_payload)
    assert reg_res.status_code == status.HTTP_201_CREATED

    login_res = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert login_res.status_code == status.HTTP_200_OK
    token_data = login_res.json()
    return token_data["access_token"], reg_res.json()["employee_id"], username


def test_staff_registration_and_login(client):
    """Test staff registration with bcrypt hashing and JWT token issuance."""
    token, emp_id, username = helper_register_and_login_staff(client, "TELLER")
    assert token is not None
    assert len(token) > 20

    # Verify /auth/me returns current staff profile
    headers = {"Authorization": f"Bearer {token}"}
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == status.HTTP_200_OK
    data = me_res.json()
    assert data["username"] == username
    assert data["role"] == "TELLER"


def test_login_invalid_password_rejection(client):
    """Test rejection when wrong password is submitted (401 Unauthorized)."""
    uid = uuid.uuid4().hex[:6]
    username = f"staff_teller_{uid}"
    password = "CorrectPassword123"

    client.post(
        "/api/v1/auth/register-staff",
        json={
            "full_name": f"Teller {uid}",
            "email": f"{username}@bankcore.internal",
            "username": username,
            "password": password,
            "role": "TELLER",
        },
    )

    # Attempt login with invalid password
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": "WrongPassword999"},
    )
    assert bad_login.status_code == status.HTTP_401_UNAUTHORIZED
    assert "Invalid username or password" in bad_login.json()["detail"]


def test_rbac_teller_forbidden_on_audit_trail(client):
    """
    Test Role-Based Access Control (RBAC):
    TELLER role attempting to read regulatory audit trail must be rejected with 403 Forbidden.
    """
    teller_token, _, _ = helper_register_and_login_staff(client, "TELLER")
    headers = {"Authorization": f"Bearer {teller_token}"}

    audit_res = client.get("/api/v1/audit-logs/", headers=headers)
    assert audit_res.status_code == status.HTTP_403_FORBIDDEN
    assert "Access forbidden" in audit_res.json()["detail"]


def test_rbac_auditor_authorized_on_audit_trail(client):
    """
    Test Role-Based Access Control (RBAC):
    AUDITOR role must be granted HTTP 200 OK access to read audit logs.
    """
    auditor_token, _, _ = helper_register_and_login_staff(client, "AUDITOR")
    headers = {"Authorization": f"Bearer {auditor_token}"}

    audit_res = client.get("/api/v1/audit-logs/", headers=headers)
    assert audit_res.status_code == status.HTTP_200_OK
    data = audit_res.json()
    assert "items" in data
    assert data["total"] > 0
    # Audit trail must show registered events
    actions = [item["action"] for item in data["items"]]
    assert "STAFF_REGISTERED" in actions or "LOGIN_SUCCESS" in actions


def test_unauthenticated_request_rejected(client):
    """Test rejection when calling a protected endpoint without Bearer token."""
    res = client.get("/api/v1/auth/me")
    assert res.status_code == status.HTTP_401_UNAUTHORIZED
