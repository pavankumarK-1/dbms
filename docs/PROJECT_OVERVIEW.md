# BANKCORE — Enterprise Banking Management & Transaction Processing System

## Executive Overview
**BANKCORE** is a high-reliability, placement-oriented core banking management and financial ledger processing platform. Developed as a capstone project for **B.E. Information Science and Engineering**, the system demonstrates rigorous relational database engineering, formal normalization (UNF $\to$ BCNF), double-entry transaction processing, pessimistic concurrency control, role-based access security, and full-stack integration using PostgreSQL 19, SQLAlchemy 2.x, FastAPI, and React.

---

## Key System Highlights

### 1. Database & Relational Modeling
- **Engine**: PostgreSQL 19 running on `localhost:5432`.
- **Normalization Proof**: Mathematically proven progression from Unnormalized Form (UNF) through 1NF, 2NF, 3NF, up to **Boyce-Codd Normal Form (BCNF)**.
- **Transitive Dependency Elimination**: Postal code locality (`postal_code`, `city`, `state`) decomposed into an independent reference table to eliminate update/deletion anomalies.
- **Double-Entry Ledger Architecture**: Transfers enforce balanced debit/credit accounting with paired transaction legs (`TRANSFER_DEBIT` and `TRANSFER_CREDIT`).
- **Data Integrity Constraints**: 48 active database-level constraints including age-gating ($\ge 18$ years), non-negative balances, valid monetary denominations, and check constraints on financial enum domains.

### 2. High-Concurrency Transaction Engine
- **Row-Level Locking**: Pessimistic concurrency control via `SELECT ... FOR UPDATE` prevents lost updates and race conditions during high-volume withdrawals.
- **Deadlock Elimination**: Global deterministic account ordering ($\min(UUID), \max(UUID)$) prevents circular lock acquisition during simultaneous bidirectional fund transfers.
- **Idempotency Protection**: Unique 128-bit idempotency keys prevent double-debiting caused by network timeouts or automated client retries.

### 3. Layered Enterprise Architecture
- **Layer 1: Frontend SPA**: React 18 single-page application with responsive customer banking portal, live ledger statements, transfer forms, and EMI amortization widgets.
- **Layer 2: API & Routing**: FastAPI RESTful controllers with Pydantic v2 data validation and OpenAPI 3.1 Swagger documentation.
- **Layer 3: Service Layer**: Pure business logic isolation (credit balance validations, loan interest math, transfer coordination).
- **Layer 4: Repository Layer**: Data access abstraction decoupling business rules from SQLAlchemy ORM operations.
- **Layer 5: Database ORM & Migrations**: SQLAlchemy 2.0 type-annotated models managed with Alembic schema migration histories.

### 4. Enterprise Security & Audit Compliance
- **Authentication**: Stateless HMAC-SHA256 JWT tokens with configurable expiration.
- **Password Hashing**: Direct `bcrypt` key derivation with 12 computational rounds.
- **Role-Based Access Control (RBAC)**: Strict role hierarchy (`TELLER`, `LOAN_OFFICER`, `BRANCH_MANAGER`, `AUDITOR`, `SYSTEM_ADMIN`).
- **SOX & ISO 27001 Audit Trail**: Immutable logging capturing actor UUID, action type, target entity, timestamp, and client IP address.

---

## Directory Structure

```text
D:\DBMS
├── database/
│   └── sql/                       # Production PostgreSQL 19 SQL suite
│       ├── basic_queries.sql      # Filtering, pagination, sorting
│       ├── joins.sql              # Relational multi-table joins
│       ├── subqueries.sql         # Nested and correlated subqueries
│       ├── aggregate_queries.sql  # Summary metrics and grouping
│       ├── advanced_queries.sql   # CTEs, recursive queries, window functions
│       ├── views.sql              # Analytical views and materialized views
│       ├── indexes.sql            # B-Tree indexing and EXPLAIN benchmarks
│       └── transaction_examples.sql # PL/pgSQL atomic stored procedures
├── backend/
│   ├── alembic/                   # Database version migration scripts
│   ├── app/
│   │   ├── api/                   # FastAPI route controllers and dependencies
│   │   ├── core/                  # App configuration and security routines
│   │   ├── db/                    # SQLAlchemy engine and session providers
│   │   ├── models/                # 9 SQLAlchemy 2.x relational ORM models
│   │   ├── repositories/          # Data access abstraction repositories
│   │   ├── schemas/               # Pydantic v2 request/response schemas
│   │   ├── services/              # Core banking domain business logic
│   │   └── static/                # Mounted React single-page application
│   ├── scripts/                   # Schema verification and SQL benchmark runners
│   └── tests/                     # Comprehensive 24-test Pytest suite
├── frontend/                      # Standalone React 18 + Vite application
└── docs/                          # Comprehensive placement documentation suite
```
