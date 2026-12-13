-- ============================================================================
-- BANKCORE - PostgreSQL 19 Views and Materialized Views
-- File: database/sql/views.sql
-- Description: Standard views for analytical reporting and materialized view
--              for precomputed aggregate metrics with concurrent refresh.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- View 1: v_customer_financial_summary
-- Calculates total deposits (assets), total active loan liability,
-- computed net worth, account count, and KYC compliance status per customer.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_customer_financial_summary AS
WITH customer_deposits AS (
    SELECT 
        ah.customer_id,
        COUNT(DISTINCT a.account_id) AS total_accounts,
        COALESCE(SUM(a.balance), 0.00) AS total_deposit_balance
    FROM account_holders ah
    JOIN accounts a ON ah.account_id = a.account_id
    WHERE a.status = 'ACTIVE'
    GROUP BY ah.customer_id
),
customer_loans AS (
    SELECT 
        l.customer_id,
        COUNT(l.loan_id) AS total_loans,
        COALESCE(SUM(l.principal_amount), 0.00) AS total_loan_principal,
        COALESCE(SUM(l.current_balance), 0.00) AS total_loan_balance
    FROM loans l
    WHERE l.status IN ('APPROVED', 'DISBURSED')
    GROUP BY l.customer_id
)
SELECT 
    c.customer_id,
    c.full_name,
    c.email,
    c.kyc_status,
    COALESCE(cd.total_accounts, 0) AS total_active_accounts,
    COALESCE(cd.total_deposit_balance, 0.00) AS total_deposits,
    COALESCE(cl.total_loans, 0) AS total_active_loans,
    COALESCE(cl.total_loan_principal, 0.00) AS total_liabilities,
    (COALESCE(cd.total_deposit_balance, 0.00) - COALESCE(cl.total_loan_balance, 0.00)) AS net_worth,
    COALESCE(cl.total_loan_balance, 0.00) AS outstanding_debt
FROM customers c
LEFT JOIN customer_deposits cd ON c.customer_id = cd.customer_id
LEFT JOIN customer_loans cl ON c.customer_id = cl.customer_id;

-- ----------------------------------------------------------------------------
-- View 2: v_daily_transaction_flow
-- Daily ledger flow aggregating credit deposits, debit withdrawals,
-- transfer volumes, and calculating daily net liquidity balance movement.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_daily_transaction_flow AS
SELECT 
    DATE(t.transaction_date) AS ledger_date,
    COUNT(t.transaction_id) AS total_transaction_count,
    COUNT(CASE WHEN t.transaction_type = 'DEPOSIT' THEN 1 END) AS deposit_count,
    COALESCE(SUM(CASE WHEN t.transaction_type = 'DEPOSIT' THEN t.amount ELSE 0 END), 0.00) AS total_deposited_amount,
    COUNT(CASE WHEN t.transaction_type = 'WITHDRAWAL' THEN 1 END) AS withdrawal_count,
    COALESCE(SUM(CASE WHEN t.transaction_type = 'WITHDRAWAL' THEN t.amount ELSE 0 END), 0.00) AS total_withdrawn_amount,
    COUNT(CASE WHEN t.transaction_type IN ('TRANSFER_DEBIT', 'TRANSFER_CREDIT') THEN 1 END) AS transfer_leg_count,
    COALESCE(SUM(CASE WHEN t.transaction_type = 'TRANSFER_DEBIT' THEN t.amount ELSE 0 END), 0.00) AS total_transferred_out,
    (COALESCE(SUM(CASE WHEN t.transaction_type = 'DEPOSIT' THEN t.amount ELSE 0 END), 0.00) - 
     COALESCE(SUM(CASE WHEN t.transaction_type = 'WITHDRAWAL' THEN t.amount ELSE 0 END), 0.00)) AS net_daily_liquidity_flow
FROM transactions t
GROUP BY DATE(t.transaction_date);

-- ----------------------------------------------------------------------------
-- Materialized View: mv_account_statistics
-- Precomputed aggregate statistics across account types and status.
-- Provides instant lookups for managerial liquidity dashboards without
-- running full table scans over transactions.
-- ----------------------------------------------------------------------------
DROP MATERIALIZED VIEW IF EXISTS mv_account_statistics CASCADE;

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

-- Create Unique Index required for CONCURRENT refresh of the materialized view
CREATE UNIQUE INDEX uq_idx_mv_account_stats 
ON mv_account_statistics (account_type, status);

-- Command to refresh materialized view without locking read queries:
-- REFRESH MATERIALIZED VIEW CONCURRENTLY mv_account_statistics;
