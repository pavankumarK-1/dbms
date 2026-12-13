# BANKCORE — Advanced SQL Suite & Query Optimization Guide

## 1. Overview & Architecture

The **BANKCORE** SQL Suite provides a comprehensive, production-grade library of PostgreSQL 19 queries, views, materialized views, indexes, and stored procedures. It is tailored for banking operations, regulatory compliance, risk assessment, and financial analytics.

### SQL File Catalog

| File | Purpose | Primary SQL Constructs |
| :--- | :--- | :--- |
| [`database/sql/basic_queries.sql`](file:///d:/DBMS/database/sql/basic_queries.sql) | Fundamental CRUD & Filtering | `SELECT`, `WHERE`, `ORDER BY`, `LIMIT`, `BETWEEN`, `IN`, `LIKE` |
| [`database/sql/joins.sql`](file:///d:/DBMS/database/sql/joins.sql) | Multi-table relational queries | `INNER JOIN`, `LEFT JOIN`, `FULL OUTER JOIN`, Self Join |
| [`database/sql/subqueries.sql`](file:///d:/DBMS/database/sql/subqueries.sql) | Nested & Correlated queries | Scalar subqueries, `IN`, `EXISTS`, `NOT EXISTS`, Correlated `WHERE` |
| [`database/sql/aggregate_queries.sql`](file:///d:/DBMS/database/sql/aggregate_queries.sql) | Summary statistics & grouping | `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `GROUP BY`, `HAVING` |
| [`database/sql/advanced_queries.sql`](file:///d:/DBMS/database/sql/advanced_queries.sql) | CTEs & Window Functions | CTEs, Recursive CTEs, `ROW_NUMBER()`, `RANK()`, `DENSE_RANK()`, `LAG()`, `LEAD()`, Running Totals |
| [`database/sql/views.sql`](file:///d:/DBMS/database/sql/views.sql) | Virtual tables & Materialized Views | `CREATE VIEW`, `CREATE MATERIALIZED VIEW`, `REFRESH MATERIALIZED VIEW CONCURRENTLY` |
| [`database/sql/indexes.sql`](file:///d:/DBMS/database/sql/indexes.sql) | Performance indexing & Benchmarks | Single B-Tree, Composite, Partial, Expression Index, `EXPLAIN (ANALYZE, BUFFERS)` |
| [`database/sql/transaction_examples.sql`](file:///d:/DBMS/database/sql/transaction_examples.sql) | Concurrency & Stored Procedures | `SAVEPOINT`, `SELECT ... FOR UPDATE`, Deadlock-free ordering, `sp_transfer_funds_atomic` |

---

## 2. Advanced Query Patterns & Engineering Concepts

### 2.1 Window Functions in Financial Ledgers
Unlike standard `GROUP BY` aggregations which collapse rows into a single summary, **Window Functions** perform calculations across a set of rows related to the current row while retaining each row's individual identity.

#### Cumulative Running Balance
```sql
SELECT 
    transaction_id,
    account_id,
    transaction_date,
    transaction_type,
    amount,
    SUM(
        CASE 
            WHEN transaction_type IN ('DEPOSIT', 'TRANSFER_CREDIT') THEN amount
            ELSE -amount
        END
    ) OVER (
        PARTITION BY account_id 
        ORDER BY transaction_date ASC 
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS calculated_running_balance,
    balance_after AS stored_snapshot_balance
FROM transactions
ORDER BY account_id, transaction_date ASC;
```
* **`PARTITION BY account_id`**: Resets running sum calculations independently for every account.
* **`ORDER BY transaction_date ASC`**: Ensures chronological ledger summation.
* **`ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`**: Defines the analytical frame from the start of the account's history up to the current transaction.

#### Lead / Lag Delta Analysis
```sql
SELECT 
    transaction_id,
    account_id,
    transaction_date,
    amount,
    LAG(amount, 1) OVER (PARTITION BY account_id ORDER BY transaction_date ASC) AS previous_amount,
    (amount - LAG(amount, 1) OVER (PARTITION BY account_id ORDER BY transaction_date ASC)) AS amount_delta
FROM transactions;
```
Used by anti-fraud algorithms to detect sudden spikes in transaction amounts compared to historical customer behavior.

### 2.2 Common Table Expressions (CTEs) & Recursive Graph Traversal
CTEs (`WITH` clauses) break complex queries into readable, modular steps.

#### Recursive CTE for Fund Flow Tracing
```sql
WITH RECURSIVE transfer_chain AS (
    -- Anchor member: Initial outbound transfers from seed accounts
    SELECT 
        t.transfer_id,
        t.source_account_id,
        t.destination_account_id,
        t.amount,
        1 AS hop_depth
    FROM transfers t
    WHERE t.status = 'COMPLETED'
    
    UNION ALL
    
    -- Recursive member: Successor hops tracing money laundering paths
    SELECT 
        child.transfer_id,
        child.source_account_id,
        child.destination_account_id,
        child.amount,
        parent.hop_depth + 1
    FROM transfers child
    JOIN transfer_chain parent ON child.source_account_id = parent.destination_account_id
    WHERE parent.hop_depth < 5
)
SELECT * FROM transfer_chain;
```

---

## 3. Database Views & Materialized Views

### 3.1 Standard Virtual Views
- **`v_customer_financial_summary`**: Aggregates customer total deposits, total loan liabilities, KYC status, and computes live **Net Worth** (`total_deposits - total_liabilities`).
- **`v_daily_transaction_flow`**: Computes daily aggregate inflows (`DEPOSIT`), outflows (`WITHDRAWAL`), transfer leg counts, and net daily liquidity balance.

### 3.2 Materialized Views & Concurrent Refresh
Standard views recompute the underlying query on every read. For expensive analytical queries, **Materialized Views** persist query results directly to disk as physical tables.

```sql
CREATE MATERIALIZED VIEW mv_account_statistics AS
SELECT 
    a.account_type,
    a.status,
    COUNT(a.account_id) AS account_count,
    COALESCE(SUM(a.balance), 0.00) AS total_balance,
    COALESCE(AVG(a.balance), 0.00) AS average_balance,
    COALESCE(MIN(a.balance), 0.00) AS min_balance,
    COALESCE(MAX(a.balance), 0.00) AS max_balance,
    NOW() AS last_refreshed_at
FROM accounts a
GROUP BY a.account_type, a.status
WITH DATA;

-- Required Unique Index for Zero-Downtime Concurrent Refreshes:
CREATE UNIQUE INDEX uq_idx_mv_account_stats 
ON mv_account_statistics (account_type, status);

-- Non-blocking Refresh Command:
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_account_statistics;
```
> [!TIP]
> `REFRESH MATERIALIZED VIEW CONCURRENTLY` updates data in place without acquiring an exclusive `ACCESS EXCLUSIVE` lock on the view, allowing concurrent reads while the refresh job runs.

---

## 4. Indexing Strategy & Query Optimization

| Index Name | Target Table | Columns / Expression | Index Type | Optimization Target |
| :--- | :--- | :--- | :--- | :--- |
| `idx_transactions_tx_date` | `transactions` | `(transaction_date DESC)` | B-Tree | Range filters, statement date sorting |
| `idx_transactions_acct_date` | `transactions` | `(account_id, transaction_date DESC)` | Composite B-Tree | Account statement lookup without sort operator |
| `idx_accounts_active_balance`| `accounts` | `(account_type, balance DESC)` WHERE status = 'ACTIVE' | Partial B-Tree | Excludes dormant/closed accounts, minimizing index size |
| `idx_customers_lower_full_name`| `customers`| `(LOWER(full_name))` | Expression B-Tree | Case-insensitive customer name search |

### Understanding `EXPLAIN (ANALYZE, BUFFERS)`
PostgreSQL's execution planner evaluates query cost:
```
Limit  (cost=5.02..5.02 rows=2 width=60) (actual time=0.074..0.075 rows=1 loops=1)
  Buffers: shared hit=6
  InitPlan expr_1
    ->  Limit  (cost=0.00..0.03 rows=1 width=16) (actual time=0.013..0.014 rows=1 loops=1)
          Buffers: shared hit=1
          ->  Seq Scan on accounts  (cost=0.00..1.42 rows=42 width=16)
  ->  Sort  (cost=4.98..4.99 rows=2 width=60) (actual time=0.073..0.074 rows=1 loops=1)
        Sort Key: transactions.transaction_date DESC
        Sort Method: quicksort  Memory: 25kB
        ->  Seq Scan on transactions  (cost=0.00..4.97 rows=2 width=60)
              Filter: (account_id = (InitPlan expr_1).col1)
Planning Time: 0.251 ms
Execution Time: 0.103 ms
```
- **`cost=X..Y`**: `X` is startup cost (time to return first row), `Y` is total cost in arbitrary disk-page I/O units.
- **`actual time=A..B`**: Real wall-clock time in milliseconds measured by PostgreSQL.
- **`Buffers: shared hit=N`**: Number of 8KB database pages retrieved directly from the RAM buffer pool (cache hit) rather than physical disk reads.

---

## 5. ACID Transactions & Concurrency Control

### 5.1 Deadlock Prevention with Deterministic Ordering
When two concurrent transactions update the same pair of accounts in reverse order (Transaction 1: A $\to$ B, Transaction 2: B $\to$ A), a **Deadlock** occurs.

BANKCORE eliminates deadlocks mathematically by enforcing a strict global locking order based on account UUID:
```sql
-- Always lock the account with the smaller UUID first, then the larger UUID:
IF p_source_account_id < p_destination_account_id THEN
    v_first_lock_id := p_source_account_id;
    v_second_lock_id := p_destination_account_id;
ELSE
    v_first_lock_id := p_destination_account_id;
    v_second_lock_id := p_source_account_id;
END IF;

PERFORM a.account_id FROM accounts a WHERE a.account_id = v_first_lock_id FOR UPDATE;
PERFORM a.account_id FROM accounts a WHERE a.account_id = v_second_lock_id FOR UPDATE;
```

### 5.2 Stored Procedure: `sp_transfer_funds_atomic`
Encapsulates fund transfers directly inside PostgreSQL:
1. Validates positive amount and distinct accounts.
2. Checks unique idempotency key against `transfers`.
3. Acquires pessimistic row locks in deterministic sequence (`SELECT ... FOR UPDATE`).
4. Checks account `ACTIVE` status and sufficient balance.
5. Updates debit and credit account balances simultaneously.
6. Records `transfers` audit record.
7. Inserts paired double-entry transaction rows (`TRANSFER_DEBIT` and `TRANSFER_CREDIT`).
8. Automatically aborts and rolls back entire operation if any constraint or exception triggers.

---

## 6. How to Run Benchmarks & Tests

```powershell
# Execute the comprehensive SQL test suite and benchmark runner
d:\DBMS\backend\.venv\Scripts\python.exe d:\DBMS\backend\scripts\run_sql_benchmarks.py

# Run the complete Pytest backend test suite
d:\DBMS\backend\.venv\Scripts\python.exe -m pytest -v
```
