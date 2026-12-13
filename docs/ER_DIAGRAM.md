# BankCore Entity-Relationship (ER) Diagram & Cardinality Guide

This document defines the formal Entity-Relationship model for the **BankCore** relational database.

---

## 1. Entity and Cardinality Overview

In BankCore, real-world banking relationships are structured to maintain referential integrity, eliminate anomalies, and support advanced operations like joint accounts and atomic transfers:

1. **Customers to Accounts ($M:N$ via `Account_Holders`):**
   - A customer can hold one or more accounts (Savings, Checking, Loan).
   - An account can be held by one or more customers (individual or joint accounts).
   - Resolved via the associative entity `Account_Holders` with cardinality $1:N$ from Customers and $1:N$ from Accounts.
2. **Accounts to Transactions ($1:N$):**
   - One account has zero, one, or many ledger transaction records.
   - Each transaction belongs strictly to exactly one account.
3. **Transfers to Transactions ($1:2$ Double-Entry Booking):**
   - A single fund transfer between two accounts produces exactly two transaction ledger rows: one debit on the source account and one credit on the destination account.
4. **Customers to Loans ($1:N$):**
   - A customer can apply for zero or more loans.
   - Each loan is issued to a specific primary customer (and can disburse into a linked account).
5. **Employees to Audit Logs ($1:N$):**
   - Bank staff perform administrative actions (approving loans, updating account status, modifying customer KYC).
   - Every sensitive action records the actor's `employee_id` in `Audit_Logs`.

---

## 2. Complete Mermaid ER Diagram

```mermaid
erDiagram
    POSTAL_CODES ||--o{ CUSTOMERS : "locates"
    CUSTOMERS ||--o{ ACCOUNT_HOLDERS : "owns"
    ACCOUNTS ||--o{ ACCOUNT_HOLDERS : "held_by"
    ACCOUNTS ||--o{ TRANSACTIONS : "records_ledger"
    ACCOUNTS ||--o{ TRANSFERS : "source_of"
    ACCOUNTS ||--o{ TRANSFERS : "destination_of"
    TRANSFERS ||--o{ TRANSACTIONS : "generates_entries"
    CUSTOMERS ||--o{ LOANS : "applies_for"
    ACCOUNTS ||--o{ LOANS : "disburses_to"
    EMPLOYEES ||--o{ LOANS : "reviews_and_approves"
    EMPLOYEES ||--o{ AUDIT_LOGS : "performs_action"

    POSTAL_CODES {
        VARCHAR(10) postal_code PK "Unique PIN/Postal code"
        VARCHAR(100) city "City / District"
        VARCHAR(100) state "State / Province"
    }

    CUSTOMERS {
        UUID customer_id PK "Unique customer identifier"
        VARCHAR(150) full_name "Legal full name"
        VARCHAR(255) email UK "Verified email address"
        VARCHAR(20) phone UK "Primary phone number"
        VARCHAR(255) street_address "Street address line"
        VARCHAR(10) postal_code FK "Postal reference"
        DATE date_of_birth "DOB for KYC / age check"
        VARCHAR(20) kyc_status "PENDING, VERIFIED, REJECTED"
        TIMESTAMPTZ created_at "Registration timestamp"
    }

    EMPLOYEES {
        UUID employee_id PK "Unique employee identifier"
        VARCHAR(150) full_name "Staff full name"
        VARCHAR(255) email UK "Staff email"
        VARCHAR(50) username UK "System login username"
        VARCHAR(255) password_hash "Bcrypt / Argon2 hash"
        VARCHAR(30) role "ADMIN, MANAGER, TELLER, AUDITOR"
        BOOLEAN is_active "Active employment status"
        TIMESTAMPTZ created_at "Creation timestamp"
    }

    ACCOUNTS {
        UUID account_id PK "Internal primary key"
        VARCHAR(20) account_number UK "Public account number (10-12 digits)"
        VARCHAR(20) account_type "SAVINGS, CHECKING, LOAN"
        NUMERIC(15_2) balance "Current cleared balance (>= 0)"
        VARCHAR(20) status "ACTIVE, DORMANT, FROZEN, CLOSED"
        VARCHAR(3) currency "Default: INR"
        TIMESTAMPTZ created_at "Account opening timestamp"
    }

    ACCOUNT_HOLDERS {
        UUID account_id PK, FK "Associated account"
        UUID customer_id PK, FK "Associated customer"
        VARCHAR(20) ownership_type "PRIMARY, JOINT, BENEFICIARY"
        BOOLEAN is_primary "Primary communication holder"
        TIMESTAMPTZ linked_at "Link timestamp"
    }

    TRANSFERS {
        UUID transfer_id PK "Unique transfer operation"
        UUID source_account_id FK "Debit account"
        UUID destination_account_id FK "Credit account"
        NUMERIC(15_2) amount "Transfer amount (> 0)"
        VARCHAR(20) status "INITIATED, COMPLETED, FAILED, REVERSED"
        VARCHAR(64) reference_number UK "Unique transaction ref code"
        VARCHAR(128) idempotency_key UK "Client idempotency token"
        VARCHAR(255) failure_reason "Reason if failed"
        TIMESTAMPTZ created_at "Transfer initiation time"
        TIMESTAMPTZ completed_at "Transfer settlement time"
    }

    TRANSACTIONS {
        UUID transaction_id PK "Unique ledger entry"
        UUID account_id FK "Account affected"
        UUID transfer_id FK "Nullable: linked transfer"
        VARCHAR(20) transaction_type "DEPOSIT, WITHDRAWAL, TRANSFER_DEBIT, TRANSFER_CREDIT"
        NUMERIC(15_2) amount "Amount of transaction (> 0)"
        NUMERIC(15_2) balance_after "Snapshot balance post-transaction"
        VARCHAR(64) reference_number "External/audit ref number"
        VARCHAR(255) description "Statement narrative"
        TIMESTAMPTZ transaction_date "Ledger posting time"
    }

    LOANS {
        UUID loan_id PK "Unique loan identifier"
        VARCHAR(20) loan_number UK "Public loan account number"
        UUID customer_id FK "Borrower"
        UUID account_id FK "Disbursement account"
        VARCHAR(30) loan_type "HOME, PERSONAL, AUTO, EDUCATION"
        NUMERIC(15_2) principal_amount "Original loan amount (> 0)"
        NUMERIC(15_2) current_balance "Outstanding balance"
        NUMERIC(5_2) interest_rate "Annual interest rate (e.g. 8.50%)"
        INTEGER term_months "Repayment duration in months"
        VARCHAR(20) status "APPLIED, APPROVED, REJECTED, DISBURSED, CLOSED"
        UUID approved_by FK "Employee who evaluated application"
        DATE application_date "Date of application"
        TIMESTAMPTZ created_at "Creation timestamp"
    }

    AUDIT_LOGS {
        UUID log_id PK "Unique log ID"
        UUID employee_id FK "Employee who performed action"
        VARCHAR(50) action "CREATE, UPDATE, DELETE, LOGIN, APPROVE"
        VARCHAR(50) entity_type "CUSTOMER, ACCOUNT, LOAN, TRANSFER"
        VARCHAR(64) entity_id "ID of affected entity"
        JSONB old_values "State before modification"
        JSONB new_values "State after modification"
        VARCHAR(45) ip_address "Client IP address"
        TIMESTAMPTZ timestamp "Event timestamp"
    }
```

---

## 3. Relationship Cardinalities Table

| Relationship | Entities Involved | Cardinality | Explanation |
| :--- | :--- | :--- | :--- |
| **Locality** | `POSTAL_CODES` $\to$ `CUSTOMERS` | $1 : N$ (One-to-Many) | One postal code covers many customer addresses. Each customer is associated with one valid postal code. |
| **Ownership** | `CUSTOMERS` $\to$ `ACCOUNT_HOLDERS` $\leftarrow$ `ACCOUNTS` | $M : N$ (Many-to-Many) | Resolved via associative entity `ACCOUNT_HOLDERS`. Allows joint accounts (multiple holders for 1 account) and multiple accounts per customer. |
| **Ledger** | `ACCOUNTS` $\to$ `TRANSACTIONS` | $1 : N$ (One-to-Many) | An account accumulates an immutable sequence of ledger entries. Every transaction impacts exactly one account. |
| **Transfer Source** | `ACCOUNTS` $\to$ `TRANSFERS` | $1 : N$ (One-to-Many) | An account can act as the origin of multiple fund transfers. |
| **Transfer Destination**| `ACCOUNTS` $\to$ `TRANSFERS` | $1 : N$ (One-to-Many) | An account can act as the recipient of multiple fund transfers. |
| **Transfer Posting** | `TRANSFERS` $\to$ `TRANSACTIONS` | $1 : 2$ (One-to-Two) | A completed transfer records two balanced ledger rows: Debit from source, Credit to destination. |
| **Borrowing** | `CUSTOMERS` $\to$ `LOANS` | $1 : N$ (One-to-Many) | A customer may apply for multiple loans over time. Each loan belongs to one primary customer applicant. |
| **Disbursement** | `ACCOUNTS` $\to$ `LOANS` | $1 : N$ (One-to-Many) | A savings or checking account receives loan disbursements and services EMI deductions. |
| **Staff Audit** | `EMPLOYEES` $\to$ `AUDIT_LOGS` | $1 : N$ (One-to-Many) | Bank employees generate immutable audit logs for regulatory oversight whenever administrative actions occur. |
