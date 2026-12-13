import sys
from pathlib import Path

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(root_dir))

from backend.app.core.config import settings
from backend.app.db.session import verify_database_connection


def main():
    print("=" * 60)
    print("BankCore: PostgreSQL Connection & SQLAlchemy 2.x Health Check")
    print("=" * 60)

    # Mask password for display
    db_uri = settings.SQLALCHEMY_DATABASE_URI
    if ":" in db_uri and "@" in db_uri:
        # replace password with asterisks
        prefix, rest = db_uri.split("@", 1)
        scheme_user, _ = prefix.rsplit(":", 1)
        masked_uri = f"{scheme_user}:******@{rest}"
    else:
        masked_uri = db_uri

    print(f"Target URL: {masked_uri}")
    print(f"Connecting to database '{settings.POSTGRES_DB}' as user '{settings.POSTGRES_USER}'...")

    try:
        info = verify_database_connection()
        print("\n[SUCCESS] Connection Established Successfully!")
        print(f"  - Database Name:    {info['database']}")
        print(f"  - Current DB User:  {info['user']}")
        print(f"  - PostgreSQL Info:  {info['version']}")
        print("\nSQLAlchemy 2.x Engine and Psycopg 3 driver are working properly.")
        return 0
    except Exception as e:
        print("\n[ERROR] Connection Failed:")
        print(f"  {type(e).__name__}: {e}")
        print("\nDiagnostics:")
        print("1. Ensure PostgreSQL service 'postgresql-x64-19' is running.")
        print("2. Check that your password in 'backend/.env' matches your postgres superuser password.")
        print("3. Ensure database 'banking_management_db' exists in pgAdmin 4.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
