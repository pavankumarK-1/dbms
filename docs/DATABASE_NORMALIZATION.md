# BankCore Database Normalization Guide: From UNF to BCNF

This document provides a rigorous, step-by-step academic and engineering demonstration of relational database normalization for **BankCore (Banking Management and Transaction Processing System)**.

---

## 1. Theoretical Foundations & Definitions

In relational database design, normalization is the systematic approach of decomposing tables to eliminate data redundancy and prevent undesirable anomalies:
- **Insertion Anomaly:** Inability to insert a record without inserting unrelated extra attributes (e.g., cannot register a customer until they open an account).
- **Update/Modification Anomaly:** Inconsistency caused when a data update must be repeated across multiple rows; if one row is missed, data becomes contradictory.
- **Deletion Anomaly:** Accidental loss of critical independent data when deleting an unrelated record (e.g., deleting an account unintentionally deletes customer profile history).

### Core Definitions:
1. **Functional Dependency (FD):** Given relation $R$, attribute set $Y$ is functionally dependent on attribute set $X$ (denoted $X \to Y$) if and only if each distinct value of $X$ in $R$ is associated with exactly one value of $Y$.
2. **Superkey:** A set of attributes $K$ in relation $R$ such that for any two distinct tuples $t_1, t_2$, $t_1[K] \ne t_2[K]$. That is, $K \to R$.
3. **Candidate Key:** A minimal superkey—a superkey from which no attribute can be removed without losing the uniqueness property.
4. **Prime Attribute:** An attribute that belongs to at least one candidate key of relation $R$.
5. **Non-Prime Attribute:** An attribute that does not belong to any candidate key of relation $R$.

---

## 2. The BankCore Universal Relation (Unnormalized Form - UNF)

Consider a single monolithic record used in a legacy flat-file or spreadsheet system to record banking operations.

### Monolithic Schema:
```text
BANK_RECORDS(
    customer_id, full_name, email, phone, street, city, state, postal_code, date_of_birth,
    account_numbers, account_types, balances, account_statuses,
    transaction_records [tx_id, tx_date, tx_type, tx_amount, tx_ref, related_acc],
    loan_records [loan_id, loan_type, principal, interest_rate, loan_status, app_date],
    employee_id, employee_name, employee_role, action, audit_timestamp
)
```

### Tabular Example of UNF:

| customer_id | full_name | email | phone | address (composite) | account_numbers (multivalued) | account_types | balances | transactions (repeating group) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `C101` | Alice Smith | `alice@bank.com` | `9876543210` | 12 MG Road, Bangalore, KA, 560001 | {`ACC1001`, `ACC1002`} | {`SAVINGS`, `CHECKING`} | {`50000.00`, `120000.00`} | {[`TX901`, `2026-11-20`, `DEP`, 50000.00], [`TX902`, `2026-11-21`, `WTH`, 2000.00]} |
| `C102` | Bob Jones | `bob@bank.com` | `9876543211` | 45 Park Ave, Mumbai, MH, 400001 | {`ACC1003`} | {`SAVINGS`} | {`75000.00`} | {[`TX903`, `2026-11-22`, `DEP`, 75000.00]} |

### Violations in UNF:
1. **Multivalued Attributes:** A single customer has multiple accounts (`account_numbers` is a set).
2. **Composite Attributes:** `address` contains street, city, state, and postal code grouped together.
3. **Repeating Groups / Nested Relations:** Multiple transactions and multiple loans exist inside a single customer tuple.

---

## 3. First Normal Form (1NF)

### Formal Definition:
A relation $R$ is in **First Normal Form (1NF)** if and only if the domain of each attribute contains only **atomic (indivisible)** values, and there are **no repeating groups or arrays**.

### Decomposition Step:
1. Atomize composite attributes: Decompose `address` into `street_address`, `city`, `state`, `postal_code`.
2. Flatten repeating groups: Each row must represent one atomic combination of Customer, Account, and Transaction.

### Flattened Table Schema:
```text
FLATTENED_BANKING_1NF(
    customer_id, full_name, email, phone, street_address, city, state, postal_code, date_of_birth,
    account_number, account_type, balance, account_status, account_created_at,
    transaction_id, transaction_type, transaction_amount, transaction_date, reference_number, description
)
```

### Analysis of Candidate Keys in 1NF:
Since a customer has multiple accounts, and an account has multiple transactions:
- Composite Candidate Key: `{account_number, transaction_id}` (or `{transaction_id}` assuming global uniqueness of transactions, but in a flattened customer-account record where an account might not yet have transactions, nulls occur unless we use composite identifiers).
- Let Primary Key = `{customer_id, account_number, transaction_id}`.

### Problems Remaining in 1NF (Anomalies):
1. **Insertion Anomaly:** We cannot register a new customer who has not yet opened an account or made a transaction without setting `account_number` and `transaction_id` to `NULL`. Since both are part of the primary key, this violates the **Entity Integrity Constraint** ($\text{Primary Key} \ne \text{NULL}$).
2. **Update Anomaly:** If customer Alice changes her phone number, we must update it in every transaction row belonging to all her accounts. If Alice has 5,000 transactions, 5,000 rows must be modified. If the update fails halfway, data is corrupt.
3. **Deletion Anomaly:** If account `ACC1003` has only one transaction `TX903` and we delete that transaction record, we accidentally delete Bob Jones's profile, balance, and account details.
4. **Root Cause:** **Partial Functional Dependencies**.

---

## 4. Second Normal Form (2NF)

### Formal Definition:
A relation $R$ is in **Second Normal Form (2NF)** if:
1. It is in **1NF**.
2. **No non-prime attribute is partially dependent on any candidate key.**  
   Every non-prime attribute must depend on the **entire** candidate key, not a proper subset of it.

### Identifying Functional Dependencies (FDs) in the 1NF Relation:
Let Primary Key = `{customer_id, account_number, transaction_id}`.

1. $FD_1: \text{customer\_id} \to \{\text{full\_name}, \text{email}, \text{phone}, \text{street\_address}, \text{city}, \text{state}, \text{postal\_code}, \text{date\_of\_birth}\}$
   - **Violation:** `{full_name, email, ...}` depends only on `customer_id`, which is a proper subset of the composite key `{customer_id, account_number, transaction_id}`. **(Partial Dependency)**
2. $FD_2: \text{account\_number} \to \{\text{account\_type}, \text{balance}, \text{status}, \text{created\_at}\}$
   - **Violation:** Account attributes depend only on `account_number`. **(Partial Dependency)**
3. $FD_3: \text{transaction\_id} \to \{\text{transaction\_type}, \text{amount}, \text{transaction\_date}, \text{reference\_number}, \text{description}\}$
   - **Violation:** Transaction attributes depend only on `transaction_id`. **(Partial Dependency)**
4. $FD_4: \text{postal\_code} \to \{\text{city}, \text{state}\}$
   - Transitive relationship present.

### Decomposition into 2NF:
We decompose the table into relations where non-prime attributes depend strictly on their full primary key:

```text
CUSTOMERS_2NF(
    customer_id (PK), full_name, email, phone, street_address, postal_code, city, state, date_of_birth
)

ACCOUNTS_2NF(
    account_number (PK), customer_id (FK), account_type, balance, status, created_at
)

TRANSACTIONS_2NF(
    transaction_id (PK), account_number (FK), transaction_type, amount, transaction_date, reference_number, description
)
```

### Anomaly Reduction in 2NF:
- **No Partial Dependencies:** Every non-prime attribute in `CUSTOMERS_2NF` depends solely on `customer_id`. Every non-prime attribute in `ACCOUNTS_2NF` depends solely on `account_number`.
- Customer registration without an account is now possible (solves insertion anomaly).
- Deleting a transaction does not delete the account or customer (solves deletion anomaly).

### Problem Remaining in 2NF:
Look at `CUSTOMERS_2NF`:
- $\text{customer\_id} \to \text{postal\_code}$
- $\text{postal\_code} \to \{\text{city}, \text{state}\}$
- Therefore, $\text{customer\_id} \to \{\text{city}, \text{state}\}$ via `postal_code`.
- This is a **Transitive Dependency** ($X \to Y$ and $Y \to Z$, where $X$ is a superkey, but $Y$ is not a superkey).

---

## 5. Third Normal Form (3NF)

### Formal Definition:
A relation $R$ is in **Third Normal Form (3NF)** if:
1. It is in **2NF**.
2. For every non-trivial functional dependency $X \to A$, at least one of the following holds:
   - $X$ is a **Superkey** of $R$, OR
   - $A$ is a **Prime Attribute** (part of a candidate key).

### Identifying Transitive Dependencies in 2NF:
In `CUSTOMERS_2NF`:
- Candidate Key: `customer_id` (and alternate key `email`).
- Consider $FD: \text{postal\_code} \to \{\text{city}, \text{state}\}$:
  - Is `postal_code` a superkey? **No.**
  - Are `city` and `state` prime attributes? **No.**
  - **Result:** Violates 3NF.

### Anomalies Caused by Transitive Dependency:
1. **Redundancy:** If 50,000 customers live in PIN code `560001`, the text string `"Bangalore"` and `"Karnataka"` is duplicated 50,000 times.
2. **Update Anomaly:** If a district is renamed, failing to update every customer record with that PIN code creates inconsistent city/state data.
3. **Insertion Anomaly:** We cannot store the city and state for a newly established postal code until a customer registers with that PIN code.

### Decomposition into 3NF:
Remove the transitively dependent attributes into a distinct postal reference relation:

```text
POSTAL_CODES(
    postal_code (PK),
    city,
    state
)

CUSTOMERS_3NF(
    customer_id (PK),
    full_name,
    email (UNIQUE),
    phone (UNIQUE),
    street_address,
    postal_code (FK references POSTAL_CODES.postal_code),
    date_of_birth,
    created_at
)
```

Now, in `CUSTOMERS_3NF`:
- In $\text{customer\_id} \to \text{postal\_code}$, `customer_id` is a superkey.
- In `POSTAL_CODES`: in $\text{postal\_code} \to \{\text{city}, \text{state}\}$, `postal_code` is a superkey.
- Both satisfy the 3NF condition.

---

## 6. Boyce-Codd Normal Form (BCNF)

### Formal Definition:
A relation $R$ is in **Boyce-Codd Normal Form (BCNF)** if and only if:
- For **every** non-trivial functional dependency $X \to A$, **$X$ is a Superkey**.

> **Note on 3NF vs BCNF:** 3NF allows the exception where $A$ is a prime attribute even if $X$ is not a superkey. BCNF removes this exception entirely. BCNF strictly forbids any determinant that is not a candidate key.

### Analysis of Banking Entities for BCNF:

#### 1. Customers Table:
- Attributes: `(customer_id, full_name, email, phone, street_address, postal_code, date_of_birth, created_at)`
- Candidate Keys:
  - $CK_1 = \{\text{customer\_id}\}$
  - $CK_2 = \{\text{email}\}$
  - $CK_3 = \{\text{phone}\}$
- Dependencies:
  - $\text{customer\_id} \to \text{all attributes}$ (Determinant is superkey $\checkmark$)
  - $\text{email} \to \text{all attributes}$ (Determinant is superkey $\checkmark$)
  - $\text{phone} \to \text{all attributes}$ (Determinant is superkey $\checkmark$)
- **Conclusion:** `CUSTOMERS` satisfies BCNF.

#### 2. Accounts & Joint Ownership (Why M:N Requires a Separate Table):
In real banking, an account can be held jointly by multiple customers (e.g., spouses, business partners), and a customer can hold multiple accounts (Savings, Current, Loan).
- If we put `customer_id` directly in `ACCOUNTS` as single-valued, an account cannot have joint holders without duplicating `account_number` rows with different `customer_id`s.
- If `{account_number, customer_id}` were the composite key of `ACCOUNTS`:
  - $\text{account\_number} \to \{\text{account\_type}, \text{balance}, \text{status}\}$
  - Here, determinant `account_number` is **not** a superkey for `{account_number, customer_id}`. This violates BCNF!
- **Engineering Solution:** Decompose into:
  1. `ACCOUNTS`: Key = `account_id` (or `account_number`). Every determinant is a candidate key. (Satisfies BCNF).
  2. `ACCOUNT_HOLDERS`: Associative table with Composite Key `{account_id, customer_id}`.
     - Determinant is `{account_id, customer_id}` which is the superkey. (Satisfies BCNF).

#### 3. Transactions & Transfers Decomposition:
In financial transfers, money leaves Account A (debit) and enters Account B (credit).
- If a transaction record stores `from_account_id` and `to_account_id` directly in the transaction ledger:
  - Single-leg deposits and cash ATM withdrawals have `to_account_id = NULL` or irrelevant columns.
  - A transfer is a single business operation composed of **two ledger entries** (Double-Entry Bookkeeping).
- **Engineering Solution for BCNF:**
  1. `TRANSFERS`: Stores the transfer intent, source account, destination account, transfer status, and timestamp.
     - Candidate key: `transfer_id`, `reference_number`.
     - All determinants are candidate keys. (Satisfies BCNF).
  2. `TRANSACTIONS`: The actual immutable ledger entries.
     - Attributes: `(transaction_id, account_id, transfer_id, transaction_type, amount, balance_after, transaction_date, description)`
     - Candidate key: `transaction_id`.
     - All determinants are candidate keys. (Satisfies BCNF).

---

## 7. Complete Functional Dependency Matrix

| Table | Candidate Keys | Functional Dependencies (FDs) | Normal Form Achieved |
| :--- | :--- | :--- | :--- |
| `POSTAL_CODES` | `{postal_code}` | `postal_code` $\to$ `city, state` | **BCNF** |
| `CUSTOMERS` | `{customer_id}`, `{email}`, `{phone}` | `customer_id` $\to$ `full_name, email, phone, street_address, postal_code, date_of_birth, created_at` | **BCNF** |
| `EMPLOYEES` | `{employee_id}`, `{email}`, `{username}` | `employee_id` $\to$ `full_name, email, username, password_hash, role, is_active, created_at` | **BCNF** |
| `ACCOUNTS` | `{account_id}`, `{account_number}` | `account_id` $\to$ `account_number, account_type, balance, status, currency, created_at` | **BCNF** |
| `ACCOUNT_HOLDERS` | `{account_id, customer_id}` | `{account_id, customer_id}` $\to$ `ownership_type, is_primary, linked_at` | **BCNF** |
| `TRANSFERS` | `{transfer_id}`, `{reference_number}` | `transfer_id` $\to$ `source_account_id, destination_account_id, amount, status, reference_number, idempotency_key, created_at` | **BCNF** |
| `TRANSACTIONS` | `{transaction_id}` | `transaction_id` $\to$ `account_id, transfer_id, transaction_type, amount, balance_after, reference_number, description, created_at` | **BCNF** |
| `LOANS` | `{loan_id}`, `{loan_number}` | `loan_id` $\to$ `customer_id, account_id, loan_type, principal_amount, current_balance, interest_rate, term_months, status, application_date, approved_by` | **BCNF** |
| `AUDIT_LOGS` | `{log_id}` | `log_id` $\to$ `employee_id, action, entity_type, entity_id, old_values, new_values, ip_address, timestamp` | **BCNF** |

---

## 8. Summary of Anomaly Resolution

```mermaid
flowchart TD
    UNF["UNF (Monolithic Table)<br>Multivalued attributes, repeating groups, composite fields"] -->|1. Atomize attributes<br>2. Remove repeating groups| NF1["1NF (Atomic Attributes)<br>Key: {cust_id, acc_num, tx_id}"]
    NF1 -->|Remove Partial Dependencies:<br>X -> Y where X is proper subset of PK| NF2["2NF (Fully Dependent on PK)<br>Split into CUSTOMERS, ACCOUNTS, TRANSACTIONS"]
    NF2 -->|Remove Transitive Dependencies:<br>X -> Y -> Z where Y is non-prime| NF3["3NF (Non-transitive)<br>Extract POSTAL_CODES"]
    NF3 -->|Enforce: For all non-trivial X -> Y,<br>X must be a Superkey| BCNF["BCNF (Boyce-Codd Normal Form)<br>Separate ACCOUNT_HOLDERS and TRANSFERS"]
```

### Anomaly Comparison Matrix:

| Anomaly Type | Unnormalized (UNF) | 1NF | 2NF | 3NF / BCNF (BankCore Final) |
| :--- | :--- | :--- | :--- | :--- |
| **Insertion Anomaly** | Severe: Cannot register customer without account and transaction. | Severe: Null values required in composite PK. | Mild: Cannot store new city/state without customer. | **Eliminated:** Customers, accounts, postal codes, and transactions can be inserted independently. |
| **Update Anomaly** | Extreme: Changing customer phone requires updating 10,000+ transaction rows. | Extreme: Redundant customer data in each transaction row. | Moderate: City/state repeated for every customer in same area. | **Eliminated:** Customer profile updated in exactly 1 row. City/state updated in 1 postal row. |
| **Deletion Anomaly** | Extreme: Deleting a transaction deletes customer and account. | Extreme: Deleting last transaction deletes account history. | Resolved for accounts, but deleting last customer deletes postal record. | **Eliminated:** Deleting a transaction leaves account and customer fully intact. Referential integrity enforced via foreign keys. |
