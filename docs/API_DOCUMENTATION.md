# BANKCORE — RESTful API Documentation

## Base Configuration
- **Base URL**: `http://localhost:8000/api/v1`
- **Interactive Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc Documentation**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Frontend Portal**: [http://localhost:8000/portal](http://localhost:8000/portal)

---

## Endpoint Catalog

### 1. System Health
| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Root information, version, and portal link | Public |
| `GET` | `/health` | Live PostgreSQL 19 connection health check | Public |

### 2. Customers
| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/customers/` | Register new customer with age $\ge 18$ validation | Public / Teller |
| `GET` | `/api/v1/customers/` | Paginated customer search with query filters | Public / Staff |
| `GET` | `/api/v1/customers/{customer_id}` | Fetch full customer profile and address | Public / Staff |
| `PUT` | `/api/v1/customers/{customer_id}` | Update customer contact & address information | Public / Staff |
| `DELETE` | `/api/v1/customers/{customer_id}` | Delete customer (blocked if active accounts exist)| Branch Manager |

### 3. Accounts
| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/accounts/` | Open new bank account (SAVINGS/CHECKING) | Public / Teller |
| `GET` | `/api/v1/accounts/` | List accounts (filter by customer, type, status) | Public / Staff |
| `GET` | `/api/v1/accounts/{account_id}` | Fetch account balance and ownership details | Public / Staff |
| `PATCH`| `/api/v1/accounts/{account_id}/status`| Change status (ACTIVE, FROZEN, CLOSED) | Branch Manager |

### 4. Transactions & Ledger
| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/transactions/deposit` | Atomic cash deposit with row locking | Public / Teller |
| `POST` | `/api/v1/transactions/withdraw` | Atomic withdrawal with balance verification | Public / Teller |
| `POST` | `/api/v1/transactions/transfer` | Double-entry inter-account transfer with idempotency | Public / Customer |
| `GET` | `/api/v1/transactions/account/{account_id}` | Get chronological transaction statement | Public / Staff |

### 5. Loans & Credit Servicing
| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/loans/apply` | Submit new loan application | Customer / Officer |
| `GET` | `/api/v1/loans/` | List loans with status and customer filters | Loan Officer |
| `POST` | `/api/v1/loans/{loan_id}/approve` | Approve loan application | Loan Officer |
| `POST` | `/api/v1/loans/{loan_id}/disburse` | Disburse principal directly into borrower account | Branch Manager |

### 6. Authentication & RBAC
| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Register new employee staff account | System Admin |
| `POST` | `/api/v1/auth/login` | Authenticate staff credentials, returns JWT | Public |
| `GET` | `/api/v1/auth/me` | Fetch active user profile and permissions | Bearer JWT |

### 7. Executive Dashboard & Audit Trail
| Method | Endpoint | Description | Auth Required |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/dashboard/metrics` | Aggregate total bank deposits, loans, accounts | Public / Staff |
| `GET` | `/api/v1/audit/trail` | View immutable system audit trail | Auditor / Admin |
