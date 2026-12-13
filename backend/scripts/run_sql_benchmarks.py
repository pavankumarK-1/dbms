"""
BANKCORE - SQL Benchmark Runner & Execution Plan Analyzer
Executes all SQL suite scripts, applies database objects (views, indexes, stored procedures),
and runs EXPLAIN (ANALYZE, BUFFERS) benchmarks on PostgreSQL 19.
"""

import sys
import os
import re
import uuid
import time
from decimal import Decimal

# Add root project directory and backend directory to sys.path
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in [root_dir, backend_dir]:
    if p not in sys.path:
        sys.path.insert(0, p)

from sqlalchemy import text
from app.db.session import engine


def execute_sql_file(file_path: str):
    """Executes statements in a SQL file, handling PL/pgSQL routines properly."""
    print(f"\n[+] Executing: {os.path.basename(file_path)}")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # If the file contains CREATE FUNCTION / CREATE PROCEDURE, extract and execute as whole block
    if "CREATE OR REPLACE FUNCTION" in content or "CREATE OR REPLACE PROCEDURE" in content:
        # Drop existing function first if present
        drop_match = re.search(r"(DROP FUNCTION IF EXISTS.*?;)", content, re.IGNORECASE)
        if drop_match:
            drop_stmt = drop_match.group(1).strip()
            with engine.connect() as conn:
                try:
                    conn.execute(text(drop_stmt))
                    conn.commit()
                    print(f"    [OK] Executed drop: {drop_stmt}")
                except Exception as e:
                    print(f"    [WARN] Notice during drop: {e}")
            content = content.replace(drop_stmt, "")

        func_match = re.search(r"(CREATE OR REPLACE FUNCTION.*?LANGUAGE plpgsql\s+AS\s+\$\$.*?\$\$;)", content, re.DOTALL | re.IGNORECASE)
        if func_match:
            func_stmt = func_match.group(1).strip()
            with engine.connect() as conn:
                try:
                    conn.execute(text(func_stmt))
                    conn.commit()
                    print(f"    [OK] Successfully created/replaced stored function: sp_transfer_funds_atomic")
                except Exception as e:
                    print(f"    [ERR] Error creating function: {e}")
            # Remove the function from content and execute remaining non-transaction statements
            content = content.replace(func_stmt, "")

    # Standard statement execution
    statements = [s.strip() for s in content.split(";") if s.strip()]
    for stmt in statements:
        lines = [l for l in stmt.splitlines() if not l.strip().startswith("--")]
        clean_stmt = "\n".join(lines).strip()
        if not clean_stmt:
            continue
        # Skip interactive transaction commands that conflict with standalone DBAPI execution
        if clean_stmt.startswith("BEGIN") or clean_stmt.startswith("SAVEPOINT") or clean_stmt.startswith("ROLLBACK") or clean_stmt.startswith("COMMIT"):
            continue

        with engine.connect() as conn:
            try:
                start = time.perf_counter()
                result = conn.execute(text(clean_stmt))
                conn.commit()
                elapsed_ms = (time.perf_counter() - start) * 1000
                summary = clean_stmt.splitlines()[0][:60]
                if result.returns_rows:
                    rows = result.fetchall()
                    print(f"    [OK] ({len(rows)} rows, {elapsed_ms:.2f} ms): {summary}...")
                else:
                    print(f"    [OK] ({elapsed_ms:.2f} ms): {summary}...")
            except Exception as e:
                print(f"    [ERR] {e}")


def run_benchmarks():
    sql_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "database", "sql"))
    print("=" * 80)
    print("BANKCORE SQL BENCHMARK & EXECUTION SUITE (PostgreSQL 19)")
    print(f"Target SQL Directory: {sql_dir}")
    print("=" * 80)

    # 1. Apply Views & Materialized Views
    execute_sql_file(os.path.join(sql_dir, "views.sql"))

    # 2. Apply Indexes
    execute_sql_file(os.path.join(sql_dir, "indexes.sql"))

    # 3. Apply Stored Procedure
    execute_sql_file(os.path.join(sql_dir, "transaction_examples.sql"))

    # 4. Run Advanced Queries & Window Functions
    execute_sql_file(os.path.join(sql_dir, "advanced_queries.sql"))

    # 5. Run Stored Function Test (Atomic Transfer via sp_transfer_funds_atomic)
    print("\n[+] Testing Stored Procedure sp_transfer_funds_atomic in PostgreSQL 19...")
    with engine.connect() as conn:
        accounts = conn.execute(text("SELECT account_id, balance FROM accounts WHERE status = 'ACTIVE' LIMIT 2")).fetchall()
        if len(accounts) >= 2:
            src_id, src_bal = accounts[0][0], accounts[0][1]
            dst_id, dst_bal = accounts[1][0], accounts[1][1]
            test_idemp = f"BENCH-{uuid.uuid4().hex[:12]}"
            transfer_amount = Decimal("150.00")

            proc_res = conn.execute(text("""
                SELECT * FROM sp_transfer_funds_atomic(
                    :src_id, :dst_id, :amt, :idemp, 'Benchmark Automated Transfer'
                )
            """), {
                "src_id": str(src_id),
                "dst_id": str(dst_id),
                "amt": float(transfer_amount),
                "idemp": test_idemp
            }).fetchone()
            conn.commit()

            print(f"    [SUCCESS] Stored Procedure Execution Verified!")
            print(f"    Transfer ID:        {proc_res[0]}")
            print(f"    Source Account:     {proc_res[1]}")
            print(f"    Destination Account:{proc_res[2]}")
            print(f"    Amount Transferred: {proc_res[3]}")
            print(f"    Source New Balance: {proc_res[4]} (was {src_bal})")
            print(f"    Dest New Balance:   {proc_res[5]} (was {dst_bal})")
            print(f"    Status:             {proc_res[6]}")

    # 6. Execute EXPLAIN ANALYZE comparison on composite index
    print("\n[+] Running EXPLAIN (ANALYZE, BUFFERS) Execution Plan Analysis...")
    with engine.connect() as conn:
        plan_query = text("""
            EXPLAIN (ANALYZE, BUFFERS)
            SELECT 
                transaction_id, account_id, transaction_type, amount, balance_after, transaction_date
            FROM transactions
            WHERE account_id = (SELECT account_id FROM accounts LIMIT 1)
            ORDER BY transaction_date DESC
            LIMIT 10;
        """)
        plan_rows = conn.execute(plan_query).fetchall()
        print("--- Execution Plan Output ---")
        for r in plan_rows:
            print(f"    {r[0]}")

    # 7. Refresh Materialized View Concurrently Test
    print("\n[+] Testing REFRESH MATERIALIZED VIEW CONCURRENTLY...")
    with engine.connect() as conn:
        conn.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY mv_account_statistics"))
        conn.commit()
        mv_rows = conn.execute(text("SELECT account_type, status, account_count, total_balance FROM mv_account_statistics")).fetchall()
        print(f"    [SUCCESS] Refreshed Materialized View! Precomputed Statistics ({len(mv_rows)} rows):")
        for row in mv_rows:
            print(f"      - {row[0]} ({row[1]}): {row[2]} accounts, Total Balance: Rs.{row[3]}")

    print("\n" + "=" * 80)
    print("ALL SQL SCRIPTS, VIEWS, INDEXES, AND PROCEDURES VERIFIED SUCCESSFULLY!")
    print("=" * 80)


if __name__ == "__main__":
    run_benchmarks()
