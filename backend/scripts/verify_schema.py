import sys
from pathlib import Path

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(root_dir))

from sqlalchemy import text
from backend.app.db.session import engine


def main():
    print("=" * 60)
    print("BankCore: PostgreSQL 19 Live Schema Verification")
    print("=" * 60)

    with engine.connect() as conn:
        # 1. Query tables in public schema
        result = conn.execute(
            text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                ORDER BY table_name;
            """)
        )
        tables = [row[0] for row in result.fetchall()]

        print(f"\n[FOUND {len(tables)} TABLES IN 'banking_management_db']:")
        for t in tables:
            print(f"  ✓ {t}")

        # 2. Check Constraints
        constraints_res = conn.execute(
            text("""
                SELECT conname, contype, relname
                FROM pg_constraint c
                JOIN pg_class t ON c.conrelid = t.oid
                JOIN pg_namespace n ON t.relnamespace = n.oid
                WHERE n.nspname = 'public' AND contype IN ('c', 'f', 'u', 'p')
                ORDER BY relname, contype;
            """)
        )
        constraints = constraints_res.fetchall()
        print(f"\n[TOTAL DATABASE CONSTRAINTS: {len(constraints)}]")

        # 3. Verify Alembic Version Table
        alembic_res = conn.execute(text("SELECT version_num FROM alembic_version;")).fetchone()
        if alembic_res:
            print(f"\n[ALEMBIC CURRENT MIGRATION VERSION]: {alembic_res[0]}")

        # Verify expected core tables exist
        expected_tables = {
            "postal_codes", "customers", "employees", "accounts",
            "account_holders", "transfers", "transactions", "loans",
            "audit_logs", "alembic_version"
        }
        missing = expected_tables - set(tables)
        if missing:
            print(f"\n[ERROR] Missing expected tables: {missing}")
            return 1

        print("\n[VERIFICATION RESULT]: All 9 BankCore domain tables + Alembic migration tracking are 100% created and active!")
        return 0


if __name__ == "__main__":
    sys.exit(main())
