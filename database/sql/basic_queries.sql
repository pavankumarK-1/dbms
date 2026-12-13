-- ============================================================================
-- BankCore Advanced SQL Suite: 01. Basic Queries
-- Concepts: SELECT, WHERE, Arithmetic, Aliasing, BETWEEN, IN, LIKE, ORDER BY, DISTINCT
-- ============================================================================

-- 1. SELECT with Column Aliasing and Calculated Financial Values
-- Calculates account balance in Lakhs and formatted currency string
SELECT 
    account_number,
    account_type,
    balance AS current_balance_inr,
    ROUND(balance / 100000.0, 4) AS balance_in_lakhs,
    currency,
    status,
    created_at
FROM accounts
ORDER BY balance DESC;

-- 2. Filtering with Compound Boolean Predicates (AND, OR, NOT)
-- Finds verified customers residing in specific Bangalore postal zones
SELECT 
    customer_id,
    full_name,
    email,
    phone,
    postal_code,
    kyc_status
FROM customers
WHERE (postal_code = '560001' OR postal_code = '560100')
  AND kyc_status = 'PENDING'
  AND NOT phone LIKE '90%'
ORDER BY full_name ASC;

-- 3. Range Filtering with BETWEEN
-- Identifies transactions processed within a high-value bracket
SELECT 
    transaction_id,
    account_id,
    transaction_type,
    amount,
    balance_after,
    transaction_date,
    reference_number
FROM transactions
WHERE amount BETWEEN 1000.00 AND 100000.00
ORDER BY amount DESC;

-- 4. Set Membership with IN
-- Filters loans for specific secured asset products
SELECT 
    loan_number,
    loan_type,
    principal_amount,
    interest_rate,
    term_months,
    status
FROM loans
WHERE loan_type IN ('HOME', 'AUTO', 'BUSINESS')
  AND status != 'REJECTED';

-- 5. Pattern Matching with LIKE / ILIKE (Case-Insensitive)
-- Finds customers with specific domain emails or names starting with A
SELECT 
    customer_id,
    full_name,
    email,
    date_of_birth
FROM customers
WHERE email ILIKE '%@bankcore.internal'
  AND full_name ILIKE 'A%'
ORDER BY date_of_birth ASC;

-- 6. Handling NULLs with IS NULL / IS NOT NULL
-- Finds loans that have not yet been assigned to an approval officer
SELECT 
    loan_id,
    loan_number,
    loan_type,
    principal_amount,
    application_date
FROM loans
WHERE approved_by IS NULL;

-- 7. Eliminating Duplicates with DISTINCT
-- Identifies distinct postal localities and active account types in system
SELECT DISTINCT postal_code FROM customers ORDER BY postal_code;
SELECT DISTINCT account_type, currency FROM accounts WHERE status = 'ACTIVE';

-- 8. Limiting and Offsetting (Pagination at Database Engine Level)
-- Retrieves page 2 of highest value accounts (5 records per page)
SELECT 
    account_number,
    account_type,
    balance
FROM accounts
ORDER BY balance DESC
LIMIT 5 OFFSET 5;
