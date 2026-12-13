from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from backend.app.core.config import settings

# Configure SQLAlchemy 2.x Engine with enterprise connection pooling
engine = create_engine(
    settings.SQLALCHEMY_DATABASE_URI,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    pool_recycle=settings.DB_POOL_RECYCLE,
    pool_pre_ping=True,  # Test connection health before dispensing from pool
    echo=False,          # Set to True in debug if raw query logging is desired
)

# Thread-safe SessionLocal factory
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that provides a transactional SQLAlchemy session.
    Automatically closes the session after request completion.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_database_connection() -> dict:
    """
    Executes a health check against PostgreSQL to verify connectivity,
    server version, and active database name.
    """
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), version(), current_user;")
        ).fetchone()

        return {
            "status": "connected",
            "database": result[0],
            "version": result[1],
            "user": result[2],
        }
