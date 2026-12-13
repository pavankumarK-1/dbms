-- ============================================================================
-- BankCore Advanced SQL Suite: 02. Joins
-- Concepts: INNER JOIN, LEFT JOIN, RIGHT JOIN, FULL OUTER JOIN, Self Join, Multi-Table
-- ============================================================================

-- 1. INNER JOIN (4 Tables)
-- Combines Customer Profile, Locality, Account Details, and Ownership Status
SELECT 
    c.full_name,
    c.email,
    p.city,
    p.state,
    a.account_number,
    a.account_type,
    a.balance,
    ah.ownership_type,
    ah.is_primary
FROM customers c
INNER JOIN postal_codes p ON c.postal_code = p.postal_code
INNER JOIN account_holders ah ON c.customer_id = ah.customer_id
INNER JOIN accounts a ON ah.account_id = a.account_id
WHERE a.status = 'ACTIVE'
ORDER BY a.balance DESC;

-- 2. LEFT JOIN (Detecting Inactive Leads / Customers Without Accounts)
-- Finds registered customers who have NOT yet opened any bank account
SELECT 
    c.customer_id,
    c.full_name,
    c.email,
    c.phone,
    c.created_at AS registered_at,
    ah.account_id
FROM customers c
LEFT JOIN account_holders ah ON c.customer_id = ah.customer_id
WHERE ah.account_id IS NULL;

-- 3. RIGHT JOIN
-- Lists all loans and pairs them with approving staff members (if approved)
SELECT 
    e.employee_id,
    e.full_name AS approving_officer,
    e.role AS staff_role,
    l.loan_number,
    l.loan_type,
    l.principal_amount,
    l.status AS loan_status
FROM employees e
RIGHT JOIN loans l ON e.employee_id = l.approved_by
ORDER BY l.principal_amount DESC;

-- 4. FULL OUTER JOIN (Financial Product Cross-Reconciliation)
-- Pairs all accounts with all loans to identify customers holding accounts without loans and vice-versa
SELECT 
    COALESCE(a.account_number, 'NO-ACCOUNT') AS account_number,
    a.balance,
    COALESCE(l.loan_number, 'NO-LOAN') AS loan_number,
    l.principal_amount,
    l.status AS loan_status
FROM accounts a
FULL OUTER JOIN loans l ON a.account_id = l.account_id;

-- 5. SELF JOIN / PAIRED JOIN (Double-Entry Transfer Reconciliation)
-- Joins the transfers table with accounts TWICE to display Source and Destination in one row
SELECT 
    t.reference_number,
    t.amount,
    t.status AS transfer_status,
    src.account_number AS source_account,
    src.balance AS source_current_balance,
    dst.account_number AS destination_account,
    dst.balance AS dest_current_balance,
    t.created_at
FROM transfers t
INNER JOIN accounts src ON t.source_account_id = src.account_id
INNER JOIN accounts dst ON t.destination_account_id = dst.account_id
ORDER BY t.created_at DESC;

-- 6. Comprehensive 5-Table Financial Audit Trail
-- Links Customers -> Account Holders -> Accounts -> Transactions -> Transfers
SELECT 
    c.full_name AS customer_name,
    a.account_number,
    tx.transaction_type,
    tx.amount,
    tx.balance_after,
    tx.reference_number,
    tr.idempotency_key,
    tx.transaction_date
FROM transactions tx
INNER JOIN accounts a ON tx.account_id = a.account_id
INNER JOIN account_holders ah ON a.account_id = ah.account_id
INNER JOIN customers c ON ah.customer_id = c.customer_id
LEFT JOIN transfers tr ON tx.transfer_id = tr.transfer_id
ORDER BY tx.transaction_date DESC
LIMIT 20;
