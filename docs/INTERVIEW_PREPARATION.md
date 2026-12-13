# BANKCORE — Campus Placement Interview Preparation & Defense Guide

> **Degree Program:** Bachelor of Engineering (B.E.) in Information Science and Engineering  
> **Course Domain:** Database Management Systems (DBMS), Distributed Transactions, System Design & Full-Stack Web Development  
> **Target Roles:** Software Development Engineer (SDE-1), Backend Engineer, Database Engineer, Financial Software Engineer

---

## 1. The 60-Second Elevator Pitch
> *"For my major project, I designed and implemented **BANKCORE**, an enterprise-grade core banking and financial ledger system built on PostgreSQL 19 and FastAPI. The project addresses core transactional challenges in banking: enforcing double-entry ledger consistency, preventing lost updates with pessimistic row-level locking (`SELECT ... FOR UPDATE`), mathematically eliminating transaction deadlocks using deterministic resource ordering, and ensuring zero double-debiting with idempotency keys.*
>
> *I formally normalized the relational schema from an unnormalized representation to Boyce-Codd Normal Form (BCNF), implemented a layered architecture separating repositories, services, and REST controllers, and optimized query performance using composite B-Tree and partial indexes with `EXPLAIN ANALYZE` benchmarks. The system is backed by a 24-test automated Pytest suite and an interactive React banking portal."*

---

## 2. Deep-Dive DBMS Technical Defense

### 2.1 Normalization Progression (UNF $\to$ BCNF)
- **1NF (First Normal Form):** Every cell holds an atomic value; no repeating groups. All multi-valued attributes (e.g., multiple accounts per customer) decomposed into separate relations.
- **2NF (Second Normal Form):** In 1NF and every non-prime attribute is fully functionally dependent on the entire primary key (no partial dependencies on composite keys). Verified in `account_holders(account_id, customer_id)`.
- **3NF (Third Normal Form):** In 2NF and no transitive functional dependencies ($X \to Y$ and $Y \to Z$). Resolved by extracting `postal_codes(postal_code, city, state)` from `customers`, eliminating update and deletion anomalies.
- **BCNF (Boyce-Codd Normal Form):** For every non-trivial functional dependency $X \to Y$, the determinant $X$ must be a **superkey**. BANKCORE satisfies BCNF across all 10 tables.

### 2.2 ACID Transactions in Core Banking
| Property | Banking Real-World Requirement | BANKCORE Implementation Mechanism |
| :--- | :--- | :--- |
| **Atomicity** | Debit from sender and credit to receiver must succeed together or both fail. | Explicit PostgreSQL transaction block (`BEGIN` ... `COMMIT`). Any exception triggers immediate `ROLLBACK`. |
| **Consistency**| Account balances must never fall below zero; age must be $\ge 18$; foreign keys must be valid. | Enforced by 48 database-level `CHECK` constraints, foreign keys with `RESTRICT`, and service-layer validations. |
| **Isolation**  | Two simultaneous withdrawals on the same account must not read stale balances. | PostgreSQL `READ COMMITTED` isolation combined with explicit **pessimistic row-level locking** (`SELECT ... FOR UPDATE`). |
| **Durability** | Once a deposit or transfer succeeds, the data survives power loss or server crash. | PostgreSQL Write-Ahead Logging (WAL) flushes ledger transactions to non-volatile disk before returning success. |

### 2.3 Concurrency Control & Deadlock Prevention
- **The Problem:** When Thread 1 transfers $A \to B$ and Thread 2 transfers $B \to A$ concurrently, Thread 1 locks Account A and waits for B, while Thread 2 locks Account B and waits for A. This creates a circular wait, triggering an abortive `deadlock_detected` error in PostgreSQL.
- **The Solution:** Deterministic resource ordering. BANKCORE sorts account IDs alphanumerically:
  $$\text{First Lock} = \min(\text{UUID}_A, \text{UUID}_B), \quad \text{Second Lock} = \max(\text{UUID}_A, \text{UUID}_B)$$
  Both transactions attempt to lock the smaller UUID first. The second transaction queues behind the first without deadlock.

---

## 3. High-Probability Interview Questions & Model Answers

### Q1: Why did you choose Pessimistic Locking over Optimistic Locking for transfers?
> **Answer:** *"Optimistic locking (using a version column) assumes low conflict frequency and fails the transaction at commit time if the version changed. In core banking, high-frequency accounts (e.g., salary payroll disbursement or popular merchant accounts) experience heavy write concurrency. Optimistic locking under high contention causes massive transaction rollback rates and degrades throughput. Pessimistic row locking (`SELECT ... FOR UPDATE`) guarantees sequential queueing and ensures every valid transfer completes without rollbacks due to conflict."*

### Q2: Why use `NUMERIC(15, 2)` instead of `FLOAT` or `DOUBLE` for monetary amounts?
> **Answer:** *"Floating-point types (`FLOAT`, `DOUBLE`) use IEEE 754 binary floating-point representation, which cannot precisely represent fractional decimal numbers like $0.10$ or $0.01$, resulting in cumulative rounding errors (e.g., $0.1 + 0.2 = 0.30000000000000004$). In banking, even a micro-cent discrepancy violates accounting balance sheets and statutory compliance. `NUMERIC(15, 2)` is an arbitrary-precision exact decimal type stored as base-10 digits, ensuring 100% mathematical precision."*

### Q3: What is the purpose of an Idempotency Key in financial APIs?
> **Answer:** *"In distributed networks, an HTTP client may send a transfer request, but a network glitch might drop the HTTP 200 response. If the client retries the request blindly, the recipient could get paid twice (double-debiting). By requiring a unique client-generated Idempotency Key (`idempotency_key`), the backend checks if a transfer with that key was already executed. If found, it returns the cached result of the original transaction without re-executing balance deductions."*

### Q4: How does a Materialized View differ from a Standard View, and why use `CONCURRENTLY`?
> **Answer:** *"A standard view is merely a stored query; it executes the underlying SQL every time it is queried. A Materialized View computes the result set once and stores it physically on disk like a table. In BANKCORE, our `mv_account_statistics` aggregates metrics across millions of accounts. Refreshing it with `REFRESH MATERIALIZED VIEW CONCURRENTLY` uses an underlying unique index to apply diffs without acquiring an exclusive table lock, allowing live customer queries to continue reading while the view updates."*

### Q5: How does column ordering affect a composite B-Tree index?
> **Answer:** *"A composite index on `(A, B)` is sorted first by A, and then within identical values of A, sorted by B. Because of this hierarchical sorting, the index can accelerate queries filtering on `WHERE A = ?` or `WHERE A = ? AND B = ?`, but CANNOT be used efficiently for a query filtering solely on `WHERE B = ?` (Leftmost Prefix Rule). In BANKCORE, our transaction index `(account_id, transaction_date DESC)` perfectly matches statement queries which filter on `account_id` and order by `transaction_date DESC`."*

### Q6: Why did you separate `PostalCode` into its own entity in 3NF?
> **Answer:** *"In the customer entity, `street_address` depends on `customer_id`, while `city` and `state` functionally depend on `postal_code`. Having `city` and `state` inside `customers` creates a transitive dependency (`customer_id` $\to$ `postal_code` $\to$ `city`). This causes redundancy (storing 'Bangalore, Karnataka' 10,000 times) and update anomalies if a postal code boundary is reclassified. Decomposing it into `postal_codes(postal_code, city, state)` ensures pure 3NF/BCNF compliance."*

### Q7: What is the Layered Architecture and why use the Repository Pattern?
> **Answer:** *"Layered Architecture separates presentation, business logic, data access, and database storage. The Repository Pattern encapsulates all data access logic (`select()`, `filter()`, `update()`) behind an abstract repository interface. This prevents SQL logic from bleeding into our business services, makes the service layer completely testable in unit tests, and allows swapping or upgrading ORM technologies without touching business rules."*

### Q8: How does JWT authentication work and how did you implement RBAC?
> **Answer:** *"We use stateless HMAC-SHA256 JWT tokens. When an employee logs in, the server verifies their bcrypt-hashed password and issues a signed JWT containing their `sub` (employee UUID), `email`, and `role`. For every protected request, our FastAPI dependency `RequireRole(['AUDITOR', 'BRANCH_MANAGER'])` inspects the decoded token claims and raises an HTTP 403 Forbidden error if the user lacks the required privilege."*

### Q9: What happens under the hood during `EXPLAIN (ANALYZE, BUFFERS)`?
> **Answer:** *"Standard `EXPLAIN` only shows the planner's estimated cost without running the query. `EXPLAIN (ANALYZE, BUFFERS)` actually executes the query in the database, measures the real wall-clock execution time in milliseconds, and counts the buffer hits (pages read from RAM buffer cache) versus read misses (physical disk I/O). In BANKCORE, this proved our composite index reduced execution time to 0.103 ms with 100% cache hits."*

### Q10: How does your double-entry ledger work?
> **Answer:** *"Every transfer produces three coordinated records: one parent `transfers` record capturing the transfer intent and status, and two immutable `transactions` rows: a `TRANSFER_DEBIT` leg subtracting money from the source account, and a `TRANSFER_CREDIT` leg adding money to the destination account. The sum of debits and credits across the bank is always zero, satisfying standard GAAP and regulatory banking accounting principles."*
