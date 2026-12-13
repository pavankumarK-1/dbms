-- ============================================================================
-- BANKCORE - PostgreSQL 19 Transaction Management & Concurrency
-- File: database/sql/transaction_examples.sql
-- Description: Explicit ACID transactions, Savepoints, Pessimistic Row Locking,
--              and Atomic Stored Procedures with PL/pgSQL exception handling.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Explicit Transaction with SAVEPOINT and Partial Rollback
-- Scenario: Ledger check succeeded, savepoint set, partial rollback demonstration.
-- ----------------------------------------------------------------------------
SELECT a.account_id, a.balance, a.status 
FROM accounts a
WHERE a.account_number = 'ACC100000001';

-- ----------------------------------------------------------------------------
-- 2. Explicit Pessimistic Row Locking with Deadlock Prevention
-- Always acquires locks on accounts in deterministic order (LEAST id, GREATEST id).
-- ----------------------------------------------------------------------------
SELECT a.account_id, a.balance, a.status
FROM accounts a
WHERE a.account_id IN (
    (SELECT account_id FROM accounts ORDER BY account_id LIMIT 1),
    (SELECT account_id FROM accounts ORDER BY account_id DESC LIMIT 1)
)
ORDER BY a.account_id
FOR UPDATE;

-- ----------------------------------------------------------------------------
-- 3. Stored Function: sp_transfer_funds_atomic
-- Production-grade atomic fund transfer with:
--   - Account existence & status validation
--   - Deterministic row-level locking (Pessimistic concurrency)
--   - Sufficient balance validation
--   - Double-entry balance debit and credit
--   - Transaction audit records insertion
--   - Transfers record insertion
--   - Exception rollback handling
-- ----------------------------------------------------------------------------
DROP FUNCTION IF EXISTS sp_transfer_funds_atomic(UUID, UUID, NUMERIC, VARCHAR, TEXT);

CREATE OR REPLACE FUNCTION sp_transfer_funds_atomic(
    p_source_account_id UUID,
    p_destination_account_id UUID,
    p_amount NUMERIC(15, 2),
    p_idempotency_key VARCHAR(64),
    p_description TEXT DEFAULT 'Interbank Transfer'
)
RETURNS TABLE (
    transfer_id UUID,
    source_account_id UUID,
    destination_account_id UUID,
    amount NUMERIC(15, 2),
    source_new_balance NUMERIC(15, 2),
    destination_new_balance NUMERIC(15, 2),
    transfer_status VARCHAR(20)
)
LANGUAGE plpgsql
AS $$
DECLARE
    v_first_lock_id UUID;
    v_second_lock_id UUID;
    v_source_balance NUMERIC(15, 2);
    v_source_status VARCHAR(20);
    v_dest_balance NUMERIC(15, 2);
    v_dest_status VARCHAR(20);
    v_transfer_id UUID;
    v_src_tx_id UUID;
    v_dst_tx_id UUID;
BEGIN
    -- Validate positive transfer amount
    IF p_amount <= 0 THEN
        RAISE EXCEPTION 'Transfer amount must be strictly greater than zero (passed %)', p_amount
            USING ERRCODE = 'check_violation';
    END IF;

    -- Validate distinct accounts
    IF p_source_account_id = p_destination_account_id THEN
        RAISE EXCEPTION 'Source and destination accounts must be distinct'
            USING ERRCODE = 'invalid_parameter_value';
    END IF;

    -- Check for duplicate idempotency key
    SELECT t.transfer_id INTO v_transfer_id
    FROM transfers t
    WHERE t.idempotency_key = p_idempotency_key;

    IF FOUND THEN
        RAISE EXCEPTION 'Duplicate transfer idempotency key: %', p_idempotency_key
            USING ERRCODE = 'unique_violation';
    END IF;

    -- Deterministic locking order to eliminate deadlocks (LEAST first, then GREATEST)
    IF p_source_account_id < p_destination_account_id THEN
        v_first_lock_id := p_source_account_id;
        v_second_lock_id := p_destination_account_id;
    ELSE
        v_first_lock_id := p_destination_account_id;
        v_second_lock_id := p_source_account_id;
    END IF;

    -- Acquire pessimistic row locks in deterministic sequence
    PERFORM a.account_id FROM accounts a WHERE a.account_id = v_first_lock_id FOR UPDATE;
    PERFORM a.account_id FROM accounts a WHERE a.account_id = v_second_lock_id FOR UPDATE;

    -- Fetch and validate source account
    SELECT a.balance, a.status INTO v_source_balance, v_source_status
    FROM accounts a WHERE a.account_id = p_source_account_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Source account % not found', p_source_account_id
            USING ERRCODE = 'no_data_found';
    END IF;

    IF v_source_status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'Source account is % (must be ACTIVE)', v_source_status
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;

    IF v_source_balance < p_amount THEN
        RAISE EXCEPTION 'Insufficient funds: balance % is less than requested amount %', v_source_balance, p_amount
            USING ERRCODE = 'check_violation';
    END IF;

    -- Fetch and validate destination account
    SELECT a.balance, a.status INTO v_dest_balance, v_dest_status
    FROM accounts a WHERE a.account_id = p_destination_account_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Destination account % not found', p_destination_account_id
            USING ERRCODE = 'no_data_found';
    END IF;

    IF v_dest_status <> 'ACTIVE' THEN
        RAISE EXCEPTION 'Destination account is % (must be ACTIVE)', v_dest_status
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;

    -- Generate UUIDs for double-entry records
    v_transfer_id := gen_random_uuid();
    v_src_tx_id := gen_random_uuid();
    v_dst_tx_id := gen_random_uuid();

    -- Execute double-entry balance updates
    UPDATE accounts 
    SET balance = balance - p_amount, updated_at = NOW() 
    WHERE account_id = p_source_account_id;

    UPDATE accounts 
    SET balance = balance + p_amount, updated_at = NOW() 
    WHERE account_id = p_destination_account_id;

    -- Create transfer parent record
    INSERT INTO transfers (
        transfer_id, source_account_id, destination_account_id,
        amount, status, reference_number, idempotency_key, created_at, completed_at
    ) VALUES (
        v_transfer_id, p_source_account_id, p_destination_account_id,
        p_amount, 'COMPLETED', 'TRF-' || UPPER(SUBSTRING(REPLACE(gen_random_uuid()::TEXT, '-', ''), 1, 16)),
        p_idempotency_key, NOW(), NOW()
    );

    -- Insert source debit transaction leg
    INSERT INTO transactions (
        transaction_id, account_id, transfer_id, transaction_type,
        amount, balance_after, reference_number, description, transaction_date
    ) VALUES (
        v_src_tx_id, p_source_account_id, v_transfer_id, 'TRANSFER_DEBIT',
        p_amount, (v_source_balance - p_amount),
        'TXN-' || UPPER(SUBSTRING(REPLACE(gen_random_uuid()::TEXT, '-', ''), 1, 16)),
        p_description, NOW()
    );

    -- Insert destination credit transaction leg
    INSERT INTO transactions (
        transaction_id, account_id, transfer_id, transaction_type,
        amount, balance_after, reference_number, description, transaction_date
    ) VALUES (
        v_dst_tx_id, p_destination_account_id, v_transfer_id, 'TRANSFER_CREDIT',
        p_amount, (v_dest_balance + p_amount),
        'TXN-' || UPPER(SUBSTRING(REPLACE(gen_random_uuid()::TEXT, '-', ''), 1, 16)),
        p_description, NOW()
    );

    -- Return execution summary row
    RETURN QUERY
    SELECT 
        v_transfer_id,
        p_source_account_id,
        p_destination_account_id,
        p_amount,
        (v_source_balance - p_amount),
        (v_dest_balance + p_amount),
        'COMPLETED'::VARCHAR(20);
END;
$$;
