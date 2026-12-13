# BankCore Database Schema & Technical Design Specification

This document provides the complete technical specification of the PostgreSQL 19 relational schema for the **BankCore** Banking Management System.

---

## 1. Architectural Principles & PostgreSQL Conventions

### 1.1 Strict Financial Accuracy (No Floating Point)
- **Rule:** Never use `FLOAT`, `DOUBLE PRECISION`, or `REAL` for monetary balances or interest calculations.
- **Reason:** Floating-point representations suffer from IEEE 754 binary rounding errors (e.g., $0.1 + 0.2 \ne 0.3$).
- **Implementation:** All monetary amounts use `NUMERIC(15, 2)`, capable of handling amounts up to 999 trillion currency units with exact decimal precision to the cent/paisa.

### 1.2 Timezone Awareness
- **Rule:** Use `TIMESTAMPTZ` (`TIMESTAMP WITH TIME ZONE`), never naive `TIMESTAMP`.
- **Reason:** Banking transactions require absolute UTC point-in-time synchronization across branches and timezones to avoid audit discrepancies.

### 1.3 Key Selection Strategy
- **Internal Primary Keys:** `UUID` (Universally Unique Identifier) generated via `gen_random_uuid()` (or application-level UUID v4). UUIDs prevent enumeration attacks (e.g., guessing `customer_id=101` vs `102`) and simplify distributed migrations.
- **Natural / Business Keys:** Public-facing identifiers (such as `account_number`, `loan_number`, `reference_number`) are alphanumeric strings with strict uniqueness constraints and dedicated B-tree indexes.

### 1.4 Referential Integrity & Deletion Safety
- **Rule:** Prevent accidental cascading deletion of financial history.
- **Implementation:** Accounts, transfers, and transactions use `ON DELETE RESTRICT` or `ON DELETE NO ACTION`. A customer cannot be deleted while active accounts exist. An account cannot be deleted while it has a non-zero balance or ledger entries. Instead, soft deletion / status update (`status = 'CLOSED'`) is used.

---

## 2. Table-by-Table Schema Specification

### 2.1 `postal_codes` (3NF / BCNF Locality Table)
Decomposes geographic data to eliminate transitive dependencies and avoid city/state duplication.

```sql
CREATE TABLE IF NOT EXISTS postal_codes (
    postal_code VARCHAR(10) PRIMARY KEY,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### 2.2 `customers`
Stores verified personal identification information for banking clients.

```sql
CREATE TABLE IF NOT EXISTS customers (
    customer_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL UNIQUE,
    street_address VARCHAR(255) NOT NULL,
    postal_code VARCHAR(10) NOT NULL REFERENCES postal_codes(postal_code) ON UPDATE CASCADE ON DELETE RESTRICT,
    date_of_birth DATE NOT NULL,
    kyc_status VARCHAR(20) NOT NULL DEFAULT 'PENDING'
        CONSTRAINT chk_customer_kyc_status CHECK (kyc_status IN ('PENDING', 'VERIFIED', 'REJECTED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_customer_dob CHECK (date_of_birth <= CURRENT_DATE - INTERVAL '18 years')
);

CREATE INDEX idx_customers_email ON customers(email);
CREATE INDEX idx_customers_phone ON customers(phone);
CREATE INDEX idx_customers_postal ON customers(postal_code);
```

### 2.3 `employees`
Internal staff responsible for teller operations, customer onboarding, loan underwriting, and system audits.

```sql
CREATE TABLE IF NOT EXISTS employees (
    employee_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'TELLER'
        CONSTRAINT chk_employee_role CHECK (role IN ('ADMIN', 'MANAGER', 'TELLER', 'AUDITOR')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_employees_username ON employees(username);
```

### 2.4 `accounts`
Holds the core financial balances and operational state for deposit/credit accounts.

```sql
CREATE TABLE IF NOT EXISTS accounts (
    account_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_number VARCHAR(20) NOT NULL UNIQUE,
    account_type VARCHAR(20) NOT NULL
        CONSTRAINT chk_account_type CHECK (account_type IN ('SAVINGS', 'CHECKING', 'LOAN')),
    balance NUMERIC(15, 2) NOT NULL DEFAULT 0.00
        CONSTRAINT chk_account_balance_positive CHECK (balance >= 0.00),
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE'
        CONSTRAINT chk_account_status CHECK (status IN ('ACTIVE', 'DORMANT', 'FROZEN', 'CLOSED')),
    currency VARCHAR(3) NOT NULL DEFAULT 'INR',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_accounts_number ON accounts(account_number);
CREATE INDEX idx_accounts_status ON accounts(status);
```

### 2.5 `account_holders` (Many-to-Many Associative Entity)
Links accounts to their constituent account holders, supporting single and joint accounts.

```sql
CREATE TABLE IF NOT EXISTS account_holders (
    account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE RESTRICT,
    customer_id UUID NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
    ownership_type VARCHAR(20) NOT NULL DEFAULT 'PRIMARY'
        CONSTRAINT chk_ownership_type CHECK (ownership_type IN ('PRIMARY', 'JOINT', 'BENEFICIARY')),
    is_primary BOOLEAN NOT NULL DEFAULT TRUE,
    linked_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (account_id, customer_id)
);

CREATE INDEX idx_account_holders_customer ON account_holders(customer_id);
```

### 2.6 `transfers` (Idempotent Fund Transfer Engine)
Records high-level inter-account transfer intent, lifecycle state, and idempotency keys to prevent duplicate payments.

```sql
CREATE TABLE IF NOT EXISTS transfers (
    transfer_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE RESTRICT,
    destination_account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE RESTRICT,
    amount NUMERIC(15, 2) NOT NULL
        CONSTRAINT chk_transfer_amount_positive CHECK (amount > 0.00),
    status VARCHAR(20) NOT NULL DEFAULT 'INITIATED'
        CONSTRAINT chk_transfer_status CHECK (status IN ('INITIATED', 'COMPLETED', 'FAILED', 'REVERSED')),
    reference_number VARCHAR(64) NOT NULL UNIQUE,
    idempotency_key VARCHAR(128) NOT NULL UNIQUE,
    failure_reason VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    CONSTRAINT chk_transfer_different_accounts CHECK (source_account_id <> destination_account_id)
);

CREATE INDEX idx_transfers_source ON transfers(source_account_id);
CREATE INDEX idx_transfers_dest ON transfers(destination_account_id);
CREATE INDEX idx_transfers_ref ON transfers(reference_number);
CREATE INDEX idx_transfers_idempotency ON transfers(idempotency_key);
```

### 2.7 `transactions` (Immutable Ledger Entries)
Double-entry bookkeeping table recording every credit and debit affecting an account.

```sql
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE RESTRICT,
    transfer_id UUID REFERENCES transfers(transfer_id) ON DELETE SET NULL,
    transaction_type VARCHAR(20) NOT NULL
        CONSTRAINT chk_transaction_type CHECK (transaction_type IN ('DEPOSIT', 'WITHDRAWAL', 'TRANSFER_DEBIT', 'TRANSFER_CREDIT')),
    amount NUMERIC(15, 2) NOT NULL
        CONSTRAINT chk_transaction_amount_positive CHECK (amount > 0.00),
    balance_after NUMERIC(15, 2) NOT NULL
        CONSTRAINT chk_transaction_balance_after CHECK (balance_after >= 0.00),
    reference_number VARCHAR(64) NOT NULL,
    description VARCHAR(255) NOT NULL,
    transaction_date TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_transactions_account_date ON transactions(account_id, transaction_date DESC);
CREATE INDEX idx_transactions_type ON transactions(transaction_type);
CREATE INDEX idx_transactions_transfer ON transactions(transfer_id);
CREATE INDEX idx_transactions_ref ON transactions(reference_number);
```

### 2.8 `loans`
Handles loan applications, interest calculations, tenure, approval status, and linked disbursement accounts.

```sql
CREATE TABLE IF NOT EXISTS loans (
    loan_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    loan_number VARCHAR(20) NOT NULL UNIQUE,
    customer_id UUID NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
    account_id UUID NOT NULL REFERENCES accounts(account_id) ON DELETE RESTRICT,
    loan_type VARCHAR(30) NOT NULL
        CONSTRAINT chk_loan_type CHECK (loan_type IN ('HOME', 'PERSONAL', 'AUTO', 'EDUCATION', 'BUSINESS')),
    principal_amount NUMERIC(15, 2) NOT NULL
        CONSTRAINT chk_loan_principal_positive CHECK (principal_amount > 0.00),
    current_balance NUMERIC(15, 2) NOT NULL
        CONSTRAINT chk_loan_balance_non_negative CHECK (current_balance >= 0.00),
    interest_rate NUMERIC(5, 2) NOT NULL
        CONSTRAINT chk_loan_interest_rate CHECK (interest_rate >= 0.00 AND interest_rate <= 100.00),
    term_months INTEGER NOT NULL
        CONSTRAINT chk_loan_term_positive CHECK (term_months > 0),
    status VARCHAR(20) NOT NULL DEFAULT 'APPLIED'
        CONSTRAINT chk_loan_status CHECK (status IN ('APPLIED', 'APPROVED', 'REJECTED', 'DISBURSED', 'CLOSED')),
    approved_by UUID REFERENCES employees(employee_id) ON DELETE SET NULL,
    application_date DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_loans_customer ON loans(customer_id);
CREATE INDEX idx_loans_account ON loans(account_id);
CREATE INDEX idx_loans_status ON loans(status);
```

### 2.9 `audit_logs`
Tracks regulatory compliance, administrative actions, and security operations with before-and-after JSON state snapshots.

```sql
CREATE TABLE IF NOT EXISTS audit_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID REFERENCES employees(employee_id) ON DELETE SET NULL,
    action VARCHAR(50) NOT NULL,
    entity_type VARCHAR(50) NOT NULL,
    entity_id VARCHAR(64) NOT NULL,
    old_values JSONB,
    new_values JSONB,
    ip_address VARCHAR(45),
    timestamp TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_logs_employee ON audit_logs(employee_id);
CREATE INDEX idx_audit_logs_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX idx_audit_logs_timestamp ON audit_logs(timestamp DESC);
```

---

## 3. Constraints & Integrity Validation Summary

| Category | Constraint Name | Enforced Rule |
| :--- | :--- | :--- |
| **Balance Integrity** | `chk_account_balance_positive` | Balance cannot drop below zero (`balance >= 0.00`). |
| **Monetary Positive** | `chk_transfer_amount_positive` | All transfers and transactions must have `amount > 0.00`. |
| **Transfer Safety** | `chk_transfer_different_accounts` | Source and destination accounts cannot be identical. |
| **KYC Age Gate** | `chk_customer_dob` | Primary customer must be at least 18 years of age. |
| **Status Consistency**| `chk_account_status`, `chk_loan_status` | Restricts statuses to valid enumerated states. |
| **Idempotency** | `transfers_idempotency_key_key` | Guarantees an identical client request is never processed twice. |
| **Ledger Snapshot** | `chk_transaction_balance_after` | Snapshot of balance post-transaction must be non-negative. |
