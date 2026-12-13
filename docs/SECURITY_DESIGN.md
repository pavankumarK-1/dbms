# BankCore Security & Identity Architecture

This document details the security principles, cryptographic implementations, authentication mechanisms, Role-Based Access Control (RBAC), and regulatory audit logging designed for **BankCore**.

---

## 1. Security Architecture Overview

BankCore implements a **Defense-in-Depth** security strategy:
```
Client Request
      │
      ▼
HTTPS / Transport Security
      │
      ▼
FastAPI OAuth2 Bearer Middleware (JWT Signature & Expiry Check)
      │
      ▼
Role-Based Access Control (RBAC Guard: ADMIN, MANAGER, TELLER, AUDITOR)
      │
      ▼
Service Layer Business Logic & Transaction Locks (Row Level)
      │
      ▼
SQLAlchemy ORM (Parameterized Queries - 100% SQL Injection Immunity)
      │
      ▼
PostgreSQL 19 Engine Constraints (CHECK, FOREIGN KEY, NOT NULL)
      │
      ▼
Immutable Regulatory Audit Trail (JSONB Snapshots & Actor Tracking)
```

---

## 2. Password Security & Cryptography

### 2.1 The Bcrypt Standard
- **Plaintext Passwords are Forbidden:** Passwords are never stored in plain text or using weak hashing algorithms (MD5, SHA-1, SHA-256 without salt).
- **Implementation:** Passwords use the `bcrypt` adaptive hashing algorithm via `passlib`.
  - **Salt Generation:** A unique 128-bit cryptographic salt is automatically generated per password, neutralizing precomputed rainbow table attacks.
  - **Work Factor:** Tuned to modern server hardware to resist offline brute-force attacks while maintaining < 150ms verification latency.

### 2.2 Verification Mechanism
```python
# Hashing during registration
pwd_hash = pwd_context.hash(raw_password)

# Constant-time verification during login (prevents timing attacks)
is_valid = pwd_context.verify(plain_password, stored_hash)
```

---

## 3. JWT Authentication Protocol

### 3.1 Token Anatomy
BankCore issues signed JSON Web Tokens (JWT) adhering to RFC 7519:
- **Header:** `{"alg": "HS256", "typ": "JWT"}`
- **Payload Claims:**
  - `sub`: Internal UUID of the authenticated staff member.
  - `role`: Staff authorization tier (`ADMIN`, `MANAGER`, `TELLER`, `AUDITOR`).
  - `iat`: Timestamp of issuance (UTC).
  - `exp`: Expiration timestamp (60 minutes from issuance).
  - `iss`: `"bankcore-auth-authority"`
- **Signature:** HMAC-SHA256 computed using `settings.SECRET_KEY`.

### 3.2 Stateless Verification
Every incoming HTTP request with `Authorization: Bearer <token>` is intercepted by `get_current_active_staff`:
1. Signature is validated against `settings.SECRET_KEY`.
2. Token expiration is verified.
3. The staff account's `is_active` flag is inspected in the database. Deactivated staff tokens are rejected immediately.

---

## 4. Role-Based Access Control (RBAC) Matrix

BankCore enforces strict separation of duties across banking personas:

| Feature / Endpoint | ADMIN | MANAGER | TELLER | AUDITOR | Unauthenticated |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Staff Registration & Login | ✅ | ❌ | ❌ | ❌ | 🔑 Login Only |
| Customer Registration & Onboarding | ✅ | ✅ | ✅ | ❌ | ❌ |
| Account Opening & KYC Updates | ✅ | ✅ | ✅ | ❌ | ❌ |
| Cash Deposits & Withdrawals | ✅ | ❌ | ✅ | ❌ | ❌ |
| Inter-Account Fund Transfers | ✅ | ✅ | ✅ | ❌ | ❌ |
| Loan Application Creation | ✅ | ✅ | ✅ | ❌ | ❌ |
| Loan Approval & Disbursement | ✅ | ✅ | ❌ | ❌ | ❌ |
| Regulatory Audit Trail (`/audit-logs`) | ✅ | ❌ | ❌ | ✅ | ❌ |
| Executive Dashboard Metrics | ✅ | ✅ | ❌ | ✅ | ❌ |

---

## 5. SQL Injection Prevention

- **Problem:** Dynamic SQL concatenation (`"SELECT * FROM users WHERE email = '" + input + "'"` ) allows attackers to inject malicious SQL commands (e.g., `' OR '1'='1`).
- **BankCore Guarantee:** 100% Parameterized Queries:
  - All database queries are constructed using SQLAlchemy 2.x `select()` statements and mapped attributes.
  - Parameters are passed separately to PostgreSQL's prepared statements as typed parameters.
  - User input is treated strictly as literal data, never as executable SQL code.

---

## 6. Regulatory Audit Trail

Section 11 mandates enterprise audit logging:
- Table: `audit_logs`
- **Captured Metadata:**
  - `employee_id`: Acting staff UUID.
  - `action`: Specific operation (`STAFF_REGISTERED`, `LOGIN_SUCCESS`, `LOAN_APPROVED`, etc.).
  - `entity_type` & `entity_id`: Target of modification.
  - `old_values` & `new_values`: JSONB before-and-after state snapshots.
  - `ip_address`: Originating client IP.
  - `timestamp`: UTC point-in-time timestamp.
- **Access Control:** Restricted strictly to `AUDITOR` and `ADMIN` roles.
