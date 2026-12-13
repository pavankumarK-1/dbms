-- ============================================================================
-- BankCore Advanced SQL Suite: 04. Aggregate Queries & Reporting
-- Concepts: GROUP BY, HAVING, Conditional Aggregation, ROLLUP, STRING_AGG
-- ============================================================================

-- 1. Standard Aggregations by Account Type
-- Reports total liquidity, account counts, and average balance across product lines
SELECT 
    account_type,
    COUNT(account_id) AS total_accounts,
    SUM(balance) AS aggregate_liquidity,
    ROUND(AVG(balance), 2) AS average_balance,
    MIN(balance) AS minimum_balance,
    MAX(balance) AS maximum_balance
FROM accounts
WHERE status = 'ACTIVE'
GROUP BY account_type
ORDER BY aggregate_liquidity DESC;

-- 2. Filtering Groups with HAVING
-- Identifies customer segments holding a collective balance exceeding 10,000 INR
SELECT 
    c.customer_id,
    c.full_name,
    COUNT(ah.account_id) AS total_accounts,
    SUM(a.balance) AS total_wealth
FROM customers c
JOIN account_holders ah ON c.customer_id = ah.customer_id
JOIN accounts a ON ah.account_id = a.account_id
GROUP BY c.customer_id, c.full_name
HAVING SUM(a.balance) >= 10000.00
ORDER BY total_wealth DESC;

-- 3. PostgreSQL Conditional Aggregation (FILTER Clause)
-- Summarizes deposit vs withdrawal amounts in a single scan without subqueries!
SELECT 
    account_id,
    COUNT(transaction_id) AS total_transactions,
    SUM(amount) FILTER (WHERE transaction_type IN ('DEPOSIT', 'TRANSFER_CREDIT')) AS total_credited,
    SUM(amount) FILTER (WHERE transaction_type IN ('WITHDRAWAL', 'TRANSFER_DEBIT')) AS total_debited,
    COUNT(transaction_id) FILTER (WHERE amount > 5000.00) AS high_value_count
FROM transactions
GROUP BY account_id
ORDER BY total_credited DESC NULLS LAST;

-- 4. Multi-Level Hierarchical Aggregation with ROLLUP
-- Generates subtotals by account_type, status, and an overall grand total for the bank!
SELECT 
    COALESCE(account_type, 'ALL-TYPES') AS account_type,
    COALESCE(status, 'ALL-STATUSES') AS status,
    COUNT(account_id) AS account_count,
    SUM(balance) AS total_balance
FROM accounts
GROUP BY ROLLUP(account_type, status)
ORDER BY account_type, status;

-- 5. Loan Portfolio Risk Concentration Analysis
-- Computes average interest rate and total principal at risk grouped by loan product
SELECT 
    loan_type,
    status AS loan_status,
    COUNT(loan_id) AS total_loans,
    SUM(principal_amount) AS total_principal,
    SUM(current_balance) AS total_outstanding,
    ROUND(AVG(interest_rate), 2) AS weighted_avg_interest_rate
FROM loans
GROUP BY loan_type, status
HAVING COUNT(loan_id) > 0
ORDER BY total_outstanding DESC;

-- 6. String Aggregation with STRING_AGG
-- Concatenates all account numbers belonging to a customer into a single comma-separated list
SELECT 
    c.full_name,
    c.email,
    STRING_AGG(a.account_number, ', ' ORDER BY a.account_number) AS associated_account_numbers,
    COUNT(a.account_id) AS total_accounts
FROM customers c
JOIN account_holders ah ON c.customer_id = ah.customer_id
JOIN accounts a ON ah.account_id = a.account_id
GROUP BY c.customer_id, c.full_name, c.email
ORDER BY total_accounts DESC;
