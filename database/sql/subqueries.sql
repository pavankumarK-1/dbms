-- ============================================================================
-- BankCore Advanced SQL Suite: 03. Subqueries & Correlated Subqueries
-- Concepts: Scalar Subqueries, Derived Tables (FROM), IN vs EXISTS, Correlated Queries
-- ============================================================================

-- 1. Scalar Subquery in WHERE Clause
-- Finds all bank accounts whose balance is strictly above the bank-wide average balance
SELECT 
    account_number,
    account_type,
    balance,
    (SELECT ROUND(AVG(balance), 2) FROM accounts WHERE status = 'ACTIVE') AS overall_avg_balance,
    ROUND(balance - (SELECT AVG(balance) FROM accounts WHERE status = 'ACTIVE'), 2) AS surplus_over_average
FROM accounts
WHERE balance > (SELECT AVG(balance) FROM accounts WHERE status = 'ACTIVE')
ORDER BY balance DESC;

-- 2. Correlated Subquery in WHERE Clause
-- Finds accounts that hold a higher balance than the average balance OF THEIR SPECIFIC ACCOUNT TYPE!
-- (e.g., comparing savings accounts only against savings accounts, and checking against checking)
SELECT 
    a.account_number,
    a.account_type,
    a.balance
FROM accounts a
WHERE a.balance > (
    SELECT AVG(inner_a.balance)
    FROM accounts inner_a
    WHERE inner_a.account_type = a.account_type
      AND inner_a.status = 'ACTIVE'
)
ORDER BY a.account_type, a.balance DESC;

-- 3. Subquery in FROM Clause (Derived Table)
-- Aggregates customer total deposits and then filters on top customers
SELECT 
    cust_summary.customer_id,
    c.full_name,
    c.email,
    cust_summary.total_balance,
    cust_summary.active_accounts_count
FROM (
    SELECT 
        ah.customer_id,
        SUM(a.balance) AS total_balance,
        COUNT(a.account_id) AS active_accounts_count
    FROM account_holders ah
    JOIN accounts a ON ah.account_id = a.account_id
    WHERE a.status = 'ACTIVE'
    GROUP BY ah.customer_id
) AS cust_summary
JOIN customers c ON cust_summary.customer_id = c.customer_id
WHERE cust_summary.total_balance >= 5000.00
ORDER BY cust_summary.total_balance DESC;

-- 4. Subquery with EXISTS vs IN (Performance Optimization Pattern)
-- Identifies customers who have executed at least one debit transaction in the last 60 days.
-- EXISTS performs a semi-join and short-circuits as soon as the first match is found!
SELECT 
    c.customer_id,
    c.full_name,
    c.phone
FROM customers c
WHERE EXISTS (
    SELECT 1 
    FROM account_holders ah
    JOIN transactions t ON ah.account_id = t.account_id
    WHERE ah.customer_id = c.customer_id
      AND t.transaction_type IN ('WITHDRAWAL', 'TRANSFER_DEBIT')
);

-- 5. Subquery with NOT EXISTS
-- Identifies accounts that have NEVER had any withdrawal or transfer debit (pure accumulator accounts)
SELECT 
    a.account_id,
    a.account_number,
    a.account_type,
    a.balance
FROM accounts a
WHERE NOT EXISTS (
    SELECT 1 
    FROM transactions t 
    WHERE t.account_id = a.account_id 
      AND t.transaction_type IN ('WITHDRAWAL', 'TRANSFER_DEBIT')
);

-- 6. Correlated Subquery for Max Transaction
-- For each customer, finds their single largest transaction without using window functions
SELECT 
    c.full_name,
    c.email,
    (
        SELECT MAX(t.amount)
        FROM account_holders ah
        JOIN transactions t ON ah.account_id = t.account_id
        WHERE ah.customer_id = c.customer_id
    ) AS peak_transaction_amount
FROM customers c
ORDER BY peak_transaction_amount DESC NULLS LAST;
