# BANKCORE — Complete System Testing & Quality Assurance Report

## Test Suite Execution Summary
- **Test Framework**: Pytest 8.3.4 with pytest-asyncio and FastAPI TestClient.
- **Total Tests Executed**: 24 tests.
- **Pass Rate**: 100% (24 Passed, 0 Failed, 0 Skipped).
- **Execution Duration**: 5.67 seconds.
- **Target Database**: PostgreSQL 19 on `localhost:5432` (`banking_management_db`).

---

## Detailed Test Case Matrix

### 1. Customer & Account CRUD (`tests/test_crud.py`)
| Test Function | Target Functionality | Input / Scenario | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| `test_system_health` | System Liveness | `GET /health` | Status 200, DB info verified | **PASSED** |
| `test_customer_registration_success` | KYC Onboarding | Valid 25-year-old applicant | Status 201, UUID assigned | **PASSED** |
| `test_customer_age_gate_rejection` | Age Gate Invariant | 16-year-old minor registration | Status 422 Unprocessable | **PASSED** |
| `test_customer_duplicate_email_conflict`| Uniqueness Guard | Duplicate email registration | Status 409 Conflict | **PASSED** |
| `test_customer_search_and_pagination`| Query Filters | `GET /customers/?search=...` | Filtered list matches query | **PASSED** |
| `test_account_opening_and_balance_check`| Account Opening | Savings account with deposit | Status 201, Balance verified | **PASSED** |
| `test_account_cannot_close_with_positive_balance`| Business Rule | Close account with ₹500 balance | Status 400 Bad Request | **PASSED** |
| `test_customer_cannot_be_deleted_with_active_account`| Referential Integrity| Delete customer with open account| Status 400 Bad Request | **PASSED** |

### 2. ACID Transactions & Concurrency (`tests/test_transactions_and_concurrency.py`)
| Test Function | Target Functionality | Input / Scenario | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| `test_deposit_and_withdrawal_atomicity` | Balance Updates | Deposit ₹1,000, Withdraw ₹400 | Final balance ₹600, ledger intact| **PASSED** |
| `test_withdrawal_insufficient_funds_rollback`| Invariant Check | Withdraw ₹10,000 from ₹500 balance | Status 400, balance unchanged | **PASSED** |
| `test_atomic_inter_account_transfer` | Double-Entry Transfer| Transfer ₹250 from Acct 1 to Acct 2| Both balances updated atomically| **PASSED** |
| `test_transfer_idempotency_protection` | Duplicate Prevention| Re-send transfer with same key | Returns existing transfer; no 2nd debit | **PASSED** |
| `test_concurrent_withdrawals_row_locking` | Race Condition | 10 concurrent withdrawals of ₹200 from ₹1,000 balance | Exactly 5 succeed, 5 fail; balance = ₹0.00 | **PASSED** |
| `test_concurrent_bidirectional_transfers_no_deadlock`| Deadlock Guard | 20 threads transferring A $\to$ B and B $\to$ A simultaneously | Zero deadlocks encountered | **PASSED** |
| `test_loan_lifecycle_and_disbursement`| Credit Underwriting | Apply ₹50,000 $\to$ Approve $\to$ Disburse | Balance credited automatically | **PASSED** |
| `test_executive_dashboard_metrics` | Financial Metrics | `GET /dashboard/metrics` | Correct sums across all accounts| **PASSED** |

### 3. Authentication & RBAC Security (`tests/test_auth_and_rbac.py`)
| Test Function | Target Functionality | Input / Scenario | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| `test_staff_registration_and_login` | Authentication | Register employee, login with password | Status 200, JWT token returned | **PASSED** |
| `test_login_invalid_password_rejection`| Security | Login with wrong password | Status 401 Unauthorized | **PASSED** |
| `test_rbac_teller_forbidden_on_audit_trail`| Access Control | `TELLER` requests audit log | Status 403 Forbidden | **PASSED** |
| `test_rbac_auditor_authorized_on_audit_trail`| Privilege Grant | `AUDITOR` requests audit log | Status 200 OK | **PASSED** |
| `test_unauthenticated_request_rejected`| Token Enforcement | Protected route with no token | Status 401 Unauthorized | **PASSED** |

### 4. Frontend Portal (`tests/test_portal.py`)
| Test Function | Target Functionality | Input / Scenario | Expected Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| `test_portal_endpoint_returns_html` | Static File Mount | `GET /portal` | Status 200, Content-Type text/html| **PASSED** |
| `test_dashboard_endpoint_returns_html`| Dashboard Alias | `GET /dashboard` | Status 200, Content-Type text/html| **PASSED** |
| `test_root_endpoint_includes_portal_link`| Navigation Link | `GET /` | Status 200, `frontend_portal` present | **PASSED** |
