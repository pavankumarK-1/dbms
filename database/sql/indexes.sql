-- ============================================================================
-- BANKCORE - PostgreSQL 19 Indexing Strategies & Optimization
-- File: database/sql/indexes.sql
-- Description: Demonstration of B-Tree indexing strategies: single-column,
--              composite, partial, and expression indexes with EXPLAIN ANALYZE.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Single-Column B-Tree Index
-- Fast filtering and range scans on transaction timestamps.
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_transactions_tx_date 
ON transactions (transaction_date DESC);

-- ----------------------------------------------------------------------------
-- 2. Composite B-Tree Index (Multi-Column)
-- Optimizes account statement lookups filtering by account_id and ordered by date.
-- Uses column order (account_id, transaction_date DESC) to support both:
--   - WHERE account_id = ?
--   - WHERE account_id = ? ORDER BY transaction_date DESC
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_transactions_acct_date 
ON transactions (account_id, transaction_date DESC);

-- ----------------------------------------------------------------------------
-- 3. Partial B-Tree Index
-- Indexes only 'ACTIVE' accounts, saving memory and disk I/O by excluding
-- FROZEN or CLOSED accounts from the index tree.
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_accounts_active_balance 
ON accounts (account_type, balance DESC) 
WHERE status = 'ACTIVE';

-- ----------------------------------------------------------------------------
-- 4. Expression / Functional Index
-- Supports case-insensitive name searches using LOWER() without requiring
-- expensive full table scans during ILIKE / LOWER() filter predicates.
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_customers_lower_full_name 
ON customers (LOWER(full_name));

CREATE INDEX IF NOT EXISTS idx_customers_lower_email 
ON customers (LOWER(email));

-- ============================================================================
-- EXPLAIN ANALYZE Benchmark Queries
-- ============================================================================

-- Benchmark A: Account transaction ledger lookup (Composite Index utilization)
EXPLAIN (ANALYZE, BUFFERS, VERBOSE)
SELECT 
    transaction_id,
    account_id,
    transaction_type,
    amount,
    balance_after,
    transaction_date
FROM transactions
WHERE account_id = (SELECT account_id FROM accounts LIMIT 1)
ORDER BY transaction_date DESC
LIMIT 20;

-- Benchmark B: Case-insensitive search utilizing Expression Index
EXPLAIN (ANALYZE, BUFFERS, VERBOSE)
SELECT 
    customer_id,
    full_name,
    email,
    kyc_status
FROM customers
WHERE LOWER(full_name) LIKE 'rahul%';

-- Benchmark C: Partial index scan on active accounts
EXPLAIN (ANALYZE, BUFFERS, VERBOSE)
SELECT 
    account_number,
    account_type,
    balance
FROM accounts
WHERE status = 'ACTIVE' AND account_type = 'SAVINGS'
ORDER BY balance DESC;
