-- ============================================================================
-- BankCore Advanced SQL Suite: 05. Advanced Queries, CTEs & Window Functions
-- Concepts: Common Table Expressions (CTEs), Recursive CTEs, Window Functions
-- ============================================================================

-- 1. Common Table Expression (CTE) - Customer Net Worth Analysis
-- Computes liquid assets (deposit accounts) minus debt liabilities (active loans)
WITH customer_assets AS (
    SELECT 
        ah.customer_id,
        COALESCE(SUM(a.balance), 0.00) AS total_assets
    FROM account_holders ah
    JOIN accounts a ON ah.account_id = a.account_id
    WHERE a.status = 'ACTIVE'
    GROUP BY ah.customer_id
),
customer_liabilities AS (
    SELECT 
        customer_id,
        COALESCE(SUM(current_balance), 0.00) AS total_liabilities
    FROM loans
    WHERE status IN ('APPROVED', 'DISBURSED')
    GROUP BY customer_id
)
SELECT 
    c.customer_id,
    c.full_name,
    c.email,
    COALESCE(ca.total_assets, 0.00) AS gross_assets,
    COALESCE(cl.total_liabilities, 0.00) AS total_debt,
    (COALESCE(ca.total_assets, 0.00) - COALESCE(cl.total_liabilities, 0.00)) AS net_worth,
    CASE 
        WHEN (COALESCE(ca.total_assets, 0.00) - COALESCE(cl.total_liabilities, 0.00)) >= 100000.00 THEN 'HIGH NET WORTH (HNW)'
        WHEN (COALESCE(ca.total_assets, 0.00) - COALESCE(cl.total_liabilities, 0.00)) >= 25000.00 THEN 'MASS AFFLUENT'
        ELSE 'STANDARD'
    END AS wealth_segment
FROM customers c
LEFT JOIN customer_assets ca ON c.customer_id = ca.customer_id
LEFT JOIN customer_liabilities cl ON c.customer_id = cl.customer_id
ORDER BY net_worth DESC;

-- 2. Recursive CTE - Multi-Hop Fund Transfer Tracing (Anti-Money Laundering / AML Graph)
-- Traces money hopping from Account A -> B -> C -> D across the transfers graph
WITH RECURSIVE transfer_chain AS (
    -- Anchor member: Initial transfers originating from a target seed account
    SELECT 
        transfer_id,
        source_account_id,
        destination_account_id,
        amount,
        created_at,
        1 AS hop_depth,
        ARRAY[source_account_id, destination_account_id] AS path
    FROM transfers
    WHERE status = 'COMPLETED'

    UNION ALL

    -- Recursive member: Find downstream transfers where destination of step N is source of step N+1
    SELECT 
        child.transfer_id,
        child.source_account_id,
        child.destination_account_id,
        child.amount,
        child.created_at,
        parent.hop_depth + 1,
        parent.path || child.destination_account_id
    FROM transfers child
    JOIN transfer_chain parent ON child.source_account_id = parent.destination_account_id
    WHERE child.status = 'COMPLETED'
      AND child.created_at >= parent.created_at
      AND NOT child.destination_account_id = ANY(parent.path) -- Prevent cycles
      AND parent.hop_depth < 5                               -- Limit recursion depth
)
SELECT 
    hop_depth,
    source_account_id,
    destination_account_id,
    amount,
    created_at,
    path
FROM transfer_chain
ORDER BY hop_depth, created_at;

-- 3. Window Function: ROW_NUMBER()
-- Extracts the TOP 3 most recent transactions for EACH account
WITH ranked_transactions AS (
    SELECT 
        account_id,
        transaction_id,
        transaction_type,
        amount,
        balance_after,
        transaction_date,
        ROW_NUMBER() OVER (
            PARTITION BY account_id 
            ORDER BY transaction_date DESC
        ) AS rank_order
    FROM transactions
)
SELECT 
    account_id,
    transaction_type,
    amount,
    balance_after,
    transaction_date
FROM ranked_transactions
WHERE rank_order <= 3
ORDER BY account_id, rank_order;

-- 4. Window Functions: RANK() vs DENSE_RANK()
-- Ranks accounts by balance, demonstrating handling of identical values
SELECT 
    account_number,
    account_type,
    balance,
    RANK() OVER (ORDER BY balance DESC) AS standard_rank,
    DENSE_RANK() OVER (ORDER BY balance DESC) AS dense_rank
FROM accounts
WHERE status = 'ACTIVE'
LIMIT 15;

-- 5. Window Functions: LAG() and LEAD() (Delta & Fraud Anomaly Detection)
-- Calculates the time delta and amount difference between consecutive transactions on an account
SELECT 
    account_id,
    transaction_date,
    transaction_type,
    amount,
    LAG(amount, 1) OVER (
        PARTITION BY account_id 
        ORDER BY transaction_date ASC
    ) AS previous_amount,
    amount - LAG(amount, 1) OVER (
        PARTITION BY account_id 
        ORDER BY transaction_date ASC
    ) AS amount_change_delta,
    LEAD(transaction_type, 1) OVER (
        PARTITION BY account_id 
        ORDER BY transaction_date ASC
    ) AS next_transaction_type
FROM transactions
ORDER BY account_id, transaction_date ASC;

-- 6. Window Function: Cumulative Running Total (Running Balance Verification)
-- Computes running balance over time to verify against the stored snapshot balance_after
SELECT 
    transaction_id,
    account_id,
    transaction_date,
    transaction_type,
    amount,
    CASE 
        WHEN transaction_type IN ('DEPOSIT', 'TRANSFER_CREDIT') THEN amount
        ELSE -amount
    END AS net_flow,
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

-- 7. Window Function: NTILE(4) (Customer Wealth Quartile Segmentation)
-- Divides all customers into 4 equal wealth quartiles (Q1 = lowest 25%, Q4 = top 25%)
SELECT 
    account_number,
    account_type,
    balance,
    NTILE(4) OVER (ORDER BY balance ASC) AS wealth_quartile
FROM accounts
WHERE status = 'ACTIVE'
ORDER BY wealth_quartile DESC, balance DESC;
